import hashlib
from datetime import datetime
import requests
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from jobs.models import Job, JobSource
from jobs.locations import detect_continent
from jobs.services import clean_text

class Command(BaseCommand):
    help = "Synchronize jobs from enabled public API sources. Link-only sources remain available in the source directory."
    def handle(self, *args, **kwargs):
        headers={"User-Agent":"KaziNova/1.0 job discovery workspace"}
        total=0
        for source in JobSource.objects.filter(is_active=True, source_type="api").exclude(api_url=""):
            try:
                data=requests.get(source.api_url,headers=headers,timeout=25).json()
                rows=self.normalize(source.name,data)
                for row in rows:
                    ext=str(row.get("id") or hashlib.sha256((row["title"]+row["company"]+row["url"]).encode()).hexdigest()[:24])
                    posted=parse_datetime(row.get("posted") or "") if row.get("posted") else None
                    location = row.get("location", "")[:160]
                    Job.objects.update_or_create(source=source,external_id=ext,defaults={"title":row["title"][:220],"company":row["company"][:180],"location":location,"continent":detect_continent(location),"work_mode":"Remote" if row.get("remote") else "","employment_type":row.get("type","")[:80],"description":clean_text(row.get("description","")),"requirements":"", "apply_url":row["url"],"posted_at":posted,"is_active":True})
                    total+=1
                source.last_synced_at=timezone.now(); source.save(update_fields=["last_synced_at"])
                self.stdout.write(self.style.SUCCESS(f"{source.name}: {len(rows)} jobs"))
            except Exception as exc:
                self.stderr.write(self.style.WARNING(f"{source.name}: {exc}"))
        self.stdout.write(self.style.SUCCESS(f"Processed {total} job records."))
    def normalize(self,name,data):
        if name=="Remotive":
            return [{"id":x.get("id"),"title":x.get("title",""),"company":x.get("company_name","Unknown"),"location":x.get("candidate_required_location","Remote"),"remote":True,"type":x.get("job_type",""),"description":x.get("description",""),"url":x.get("url",""),"posted":x.get("publication_date","")} for x in data.get("jobs",[]) if x.get("title") and x.get("url")]
        if name=="Arbeitnow":
            return [{"id":x.get("slug"),"title":x.get("title",""),"company":x.get("company_name","Unknown"),"location":x.get("location",""),"remote":x.get("remote",False),"type":"","description":x.get("description",""),"url":x.get("url","")} for x in data.get("data",[]) if x.get("title") and x.get("url")]
        if name=="Remote OK" and isinstance(data,list):
            return [{"id":x.get("id"),"title":x.get("position",""),"company":x.get("company","Unknown"),"location":x.get("location","Remote"),"remote":True,"type":"","description":x.get("description",""),"url":x.get("url") or x.get("apply_url","")} for x in data if isinstance(x,dict) and x.get("position") and (x.get("url") or x.get("apply_url"))]
        return []
