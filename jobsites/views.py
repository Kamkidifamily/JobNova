from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import MAX_CATEGORIES, CategoryForm, JobLinkForm, JobSiteForm, categories_for
from .models import Category, JobLink, JobSite, SiteListing
from .scanner import page_title, scan_site

MAX_SITES_PER_USER = 25
MAX_LINKS_PER_USER = 500


def visible_sites(user):
    return JobSite.objects.filter(Q(is_global=True) | Q(owner=user))


def _back(tab, cat=""):
    url = reverse("jobsites:index") + "?tab=" + tab
    return redirect(url + ("&cat=" + str(cat) if cat else ""))


def _errors(form):
    return " ".join(str(e) for errs in form.errors.values() for e in errs)


@login_required
def index(request):
    u = request.user
    tab = request.GET.get("tab", "links")
    if tab not in ("links", "sites"):
        tab = "links"
    cat = request.GET.get("cat", "")
    q = request.GET.get("q", "").strip()[:100]
    cats = list(categories_for(u).annotate(
        n_links=Count("links", filter=Q(links__owner=u), distinct=True),
        n_sites=Count("sites", filter=Q(sites__is_global=True) | Q(sites__owner=u), distinct=True)))

    links = JobLink.objects.filter(owner=u).select_related("group")
    sites = visible_sites(u).select_related("group").annotate(n=Count("listings")).order_by("is_global", "name")
    listings = SiteListing.objects.filter(site__in=visible_sites(u)).select_related("site", "site__group")

    if cat == "none":
        links, sites, listings = links.filter(group__isnull=True), sites.filter(group__isnull=True), listings.filter(site__group__isnull=True)
    elif cat.isdigit():
        links, sites, listings = links.filter(group_id=cat), sites.filter(group_id=cat), listings.filter(site__group_id=cat)
    for w in q.split()[:6]:
        links = links.filter(Q(title__icontains=w) | Q(company__icontains=w) | Q(location__icontains=w) | Q(notes__icontains=w))
        listings = listings.filter(title__icontains=w)

    return render(request, "jobsites/index.html", {
        "tab": tab, "cat": cat, "q": q, "cats": cats,
        "links": Paginator(links, 30).get_page(request.GET.get("lpage")),
        "sites": sites,
        "page": Paginator(listings, 30).get_page(request.GET.get("page")),
        "site_form": JobSiteForm(user=u), "link_form": JobLinkForm(user=u), "cat_form": CategoryForm(),
        "n_links": JobLink.objects.filter(owner=u).count(),
    })


# ---------- manual job links ----------
@login_required
@require_POST
def link_add(request):
    u = request.user
    if JobLink.objects.filter(owner=u).count() >= MAX_LINKS_PER_USER:
        messages.error(request, "You have reached %d saved links. Remove some first." % MAX_LINKS_PER_USER)
        return _back("links")
    form = JobLinkForm(request.POST, user=u)
    if not form.is_valid():
        messages.error(request, _errors(form))
        return _back("links")
    if JobLink.objects.filter(owner=u, url=form.cleaned_data["url"]).exists():
        messages.info(request, "You already saved that job link.")
        return _back("links")
    link = form.save(commit=False)
    link.owner = u
    if not link.title:
        link.title = page_title(link.url) or link.domain
    form.save()
    messages.success(request, "Saved: %s" % link.title)
    return _back("links")


@login_required
def link_edit(request, pk):
    link = get_object_or_404(JobLink, pk=pk, owner=request.user)
    form = JobLinkForm(request.POST or None, instance=link, user=request.user)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Updated.")
            return _back("links")
        messages.error(request, _errors(form))
    return render(request, "jobsites/link_edit.html", {"form": form, "link": link})


@login_required
@require_POST
def link_delete(request, pk):
    get_object_or_404(JobLink, pk=pk, owner=request.user).delete()
    messages.success(request, "Job link removed.")
    return _back("links")


@login_required
@require_POST
def link_move(request, pk):
    link = get_object_or_404(JobLink, pk=pk, owner=request.user)
    gid = request.POST.get("group", "")
    link.group = categories_for(request.user).filter(pk=gid).first() if gid.isdigit() else None
    link.save(update_fields=["group"])
    return _back("links", request.POST.get("cat", ""))


@login_required
def link_go(request, pk):
    return redirect(get_object_or_404(JobLink, pk=pk, owner=request.user).url)


# ---------- categories ----------
@login_required
@require_POST
def cat_add(request):
    u = request.user
    form = CategoryForm(request.POST)
    tab = request.POST.get("tab", "links")
    if not form.is_valid():
        messages.error(request, _errors(form))
    elif Category.objects.filter(owner=u).count() >= MAX_CATEGORIES:
        messages.error(request, "You can create up to %d categories." % MAX_CATEGORIES)
    elif categories_for(u).filter(name__iexact=form.cleaned_data["name"].strip()).exists():
        messages.info(request, "That category already exists.")
    else:
        c = form.save(commit=False)
        c.owner, c.name = u, " ".join(c.name.split())[:40]
        c.save()
        messages.success(request, "Category '%s' created." % c.name)
    return _back(tab)


@login_required
@require_POST
def cat_delete(request, pk):
    c = get_object_or_404(Category, pk=pk)
    if not (c.owner_id == request.user.id or (c.owner_id is None and request.user.is_staff)):
        raise Http404
    name = c.name
    c.delete()
    messages.success(request, "Category '%s' deleted. Its items are now uncategorised." % name)
    return _back(request.POST.get("tab", "links"))


# ---------- job sites ----------
@login_required
@require_POST
def add(request):
    u = request.user
    if not u.is_staff and JobSite.objects.filter(owner=u).count() >= MAX_SITES_PER_USER:
        messages.error(request, "You can save up to %d job sites." % MAX_SITES_PER_USER)
        return _back("sites")
    form = JobSiteForm(request.POST, user=u)
    if not form.is_valid():
        messages.error(request, _errors(form))
        return _back("sites")
    if visible_sites(u).filter(url__iexact=form.cleaned_data["url"]).exists():
        messages.info(request, "That site is already in your list.")
        return _back("sites")
    site = form.save(commit=False)
    site.owner = u
    if not u.is_staff:
        site.is_global = False
    if not site.name:
        site.name = site.domain.split(".")[0].replace("-", " ").title() or site.domain
    form.save()
    scan_site(site)
    messages.success(request, "%s added. %s" % (site.name, site.last_status))
    return _back("sites")


def _get_visible(request, pk):
    site = get_object_or_404(JobSite, pk=pk)
    if not (site.is_global or site.owner_id == request.user.id):
        raise Http404
    return site


@login_required
@require_POST
def site_move(request, pk):
    site = _get_visible(request, pk)
    if site.owner_id != request.user.id and not request.user.is_staff:
        raise Http404
    gid = request.POST.get("group", "")
    site.group = categories_for(request.user).filter(pk=gid).first() if gid.isdigit() else None
    site.save(update_fields=["group"])
    return _back("sites", request.POST.get("cat", ""))


@login_required
@require_POST
def scan(request, pk):
    site = _get_visible(request, pk)
    if not request.user.is_staff and site.last_scanned and site.last_scanned > timezone.now() - timedelta(minutes=5):
        messages.info(request, "%s was checked a few minutes ago. Try again shortly." % site.name)
        return _back("sites")
    scan_site(site)
    messages.success(request, "%s: %s" % (site.name, site.last_status))
    return _back("sites")


@login_required
@require_POST
def delete(request, pk):
    site = _get_visible(request, pk)
    if site.owner_id != request.user.id and not request.user.is_staff:
        raise Http404
    name = site.name
    site.delete()
    messages.success(request, "%s removed." % name)
    return _back("sites")


@login_required
def go(request, pk):
    listing = get_object_or_404(SiteListing.objects.select_related("site"), pk=pk)
    if not (listing.site.is_global or listing.site.owner_id == request.user.id):
        raise Http404
    return redirect(listing.url)
