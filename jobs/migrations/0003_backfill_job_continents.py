from django.db import migrations

MAPPING = {
    "kenya": "Africa", "uganda": "Africa", "rwanda": "Africa", "tanzania": "Africa", "ethiopia": "Africa", "nigeria": "Africa", "ghana": "Africa", "south africa": "Africa", "egypt": "Africa", "africa": "Africa",
    "india": "Asia", "singapore": "Asia", "japan": "Asia", "south korea": "Asia", "united arab emirates": "Asia", "asia": "Asia",
    "united kingdom": "Europe", "germany": "Europe", "netherlands": "Europe", "france": "Europe", "ireland": "Europe", "portugal": "Europe", "europe": "Europe", "emea": "Europe",
    "united states": "North America", "canada": "North America", "mexico": "North America", "north america": "North America",
    "brazil": "South America", "argentina": "South America", "colombia": "South America", "chile": "South America", "south america": "South America",
    "australia": "Oceania", "new zealand": "Oceania", "oceania": "Oceania",
}

def populate(apps, schema_editor):
    Job = apps.get_model("jobs", "Job")
    for job in Job.objects.filter(continent="").only("id", "location").iterator():
        value = (job.location or "").lower()
        for term, continent in MAPPING.items():
            if term in value:
                job.continent = continent
                break
        if not job.continent and ("remote" in value or "worldwide" in value):
            job.continent = "Global / Remote"
        if job.continent:
            job.save(update_fields=["continent"])

class Migration(migrations.Migration):
    dependencies = [("jobs", "0002_jobclick_passwordrecoverycode_profilelink_and_more")]
    operations = [migrations.RunPython(populate, migrations.RunPython.noop)]
