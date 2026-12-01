from django.db import models


class Place(models.Model):
    session_key = models.CharField(max_length=40, db_index=True)
    address = models.CharField(max_length=500)
    lat = models.FloatField()
    long = models.FloatField()

    class Meta:
        db_table = "places"
        ordering = ["id"]

    def __str__(self):
        return self.address
