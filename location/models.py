from django.db import models


class Places(models.Model):
    name = models.CharField(max_length=100)
    country = models.CharField(max_length=100, blank=True, default="")
    description = models.TextField(blank=True, null=True)
    latitude = models.FloatField()
    longitude = models.FloatField()
    featured = models.BooleanField(default=False)  # shown on the home page
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    @property
    def cover_image(self):
        """URL of the first uploaded image, or None."""
        first = self.images.first()
        if first and first.image:
            return first.image.url
        return None


class PlaceImage(models.Model):
    location = models.ForeignKey(
        Places, related_name="images", on_delete=models.CASCADE
    )
    image = models.ImageField(upload_to="location_images/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.location.name}"
