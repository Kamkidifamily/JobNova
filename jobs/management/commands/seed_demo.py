from datetime import timedelta
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone
from jobs.models import Application, CVTemplate, Job, JobSource, UserProfile
from jobs.locations import detect_continent

SOURCES = [
("BrighterMonday Kenya","https://www.brightermonday.co.ke/jobs","Kenya","link",""),
("MyJobMag Kenya","https://www.myjobmag.co.ke/","Kenya","link",""),
("Fuzu Kenya","https://www.fuzu.com/kenya/jobs","Kenya","link",""),
("Career Point Kenya","https://www.careerpointkenya.co.ke/","Kenya","link",""),
("Public Service Commission Kenya","https://www.publicservice.go.ke/","Kenya","link",""),
("LinkedIn Jobs","https://www.linkedin.com/jobs/","Global","link",""),
("Indeed","https://www.indeed.com/worldwide","Global","link",""),
("Glassdoor","https://www.glassdoor.com/Job/index.htm","Global","link",""),
("Wellfound","https://wellfound.com/jobs","Startup","link",""),
("We Work Remotely","https://weworkremotely.com/","Remote","link",""),
("Remote OK","https://remoteok.com/","Remote","api","https://remoteok.com/api"),
("Remotive","https://remotive.com/remote-jobs","Remote","api","https://remotive.com/api/remote-jobs"),
("Arbeitnow","https://www.arbeitnow.com/","Remote","api","https://www.arbeitnow.com/api/job-board-api"),
("UN Careers","https://careers.un.org/","International organizations","link",""),
]
JOBS = [
("demo-1","Senior Data Analyst","SavannaPay","Nairobi, Kenya","Hybrid","Full time","KES 180k–240k / month","Turn customer and transaction data into product insights. Build executive dashboards and partner with product teams.","5+ years analytics; advanced SQL; Python; Power BI; stakeholder communication; fintech experience preferred."),
("demo-2","Product Operations Manager","Rift Labs","Nairobi, Kenya","Hybrid","Full time","","Own operating rhythms for a fast-growing product organization and improve cross-functional delivery.","Operations strategy; project management; Jira; reporting; process design; strong written communication."),
("demo-3","Customer Success Lead — Africa","CloudPeak","Remote — Africa","Remote","Full time","USD 45k–60k","Lead onboarding, adoption and retention for enterprise customers across Africa.","SaaS customer success; CRM; onboarding; account management; data-driven decision making."),
("demo-4","Backend Engineer (Python/Django)","BlueCurrent","Remote","Remote","Contract","USD 3.5k–5k / month","Build reliable multi-tenant services and APIs for a workflow automation platform.","Python; Django; PostgreSQL; REST APIs; Docker; cloud infrastructure; automated testing."),
("demo-5","Monitoring & Evaluation Officer","ImpactBridge","Kisumu, Kenya","On-site","Full time","","Manage program indicators, data quality, partner reporting and learning reviews.","M&E frameworks; KoboToolbox; Excel; data analysis; donor reporting; facilitation."),
("demo-6","UI/UX Designer","Sunset Studio","Remote — EMEA","Remote","Full time","","Design clear workflows and polished interfaces for B2B SaaS products.","Figma; design systems; user research; prototyping; accessibility; SaaS dashboards."),
]
class Command(BaseCommand):
    help = "Seed KaziNova sources and safe demonstration data"
    def handle(self, *args, **kwargs):
        source_map={}
        for name,url,market,kind,api in SOURCES:
            source_map[name],_=JobSource.objects.update_or_create(name=name, defaults={"url":url,"market":market,"source_type":kind,"api_url":api,"is_active":True})
        src=source_map["BrighterMonday Kenya"]
        for i,(ext,title,company,location,mode,etype,salary,desc,req) in enumerate(JOBS):
            Job.objects.update_or_create(source=src, external_id=ext, defaults={"title":title,"company":company,"location":location,"continent":detect_continent(location),"work_mode":mode,"employment_type":etype,"salary":salary,"description":desc,"requirements":req,"apply_url":"https://www.brightermonday.co.ke/jobs","posted_at":timezone.now()-timedelta(days=i),"deadline":timezone.localdate()+timedelta(days=21-i)})
        user, created=User.objects.get_or_create(username="demo", defaults={"email":"demo@kazinova.local", "first_name":"Amina"})
        if created: user.set_password("KaziNovaDemo!2026"); user.save()
        UserProfile.objects.update_or_create(user=user, defaults={"full_name":"Amina Njeri","headline":"Data & Operations Analyst","email":"demo@kazinova.local","phone":"+254 700 000 000","location":"Nairobi, Kenya","professional_summary":"Data and operations professional who turns complex information into clear decisions and dependable workflows.","skills":"Python, SQL, Power BI, Excel, stakeholder communication, project management, reporting","experience":"Built automated performance dashboards used by senior leaders.\nImproved weekly reporting turnaround by standardizing data workflows.\nPartnered with product and operations teams to translate business needs into measurable outcomes.","education":"BSc Information Systems — Example University","certifications":"Google Data Analytics Certificate"})
        CVTemplate.objects.get_or_create(user=user,name="Ocean Modern",defaults={"layout":"modern","accent_color":"#0E7490","is_default":True})
        self.stdout.write(self.style.SUCCESS("KaziNova demo seeded. Login: demo / KaziNovaDemo!2026"))
