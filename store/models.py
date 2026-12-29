from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

class Platform(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
    
class Game(models.Model):
    CONDITION_CHOICES = [
        ("new", "New"),
        ("used", "Used"),
    ]

    title = models.CharField(max_length=200)
    platform = models.ForeignKey(Platform, on_delete=models.PROTECT)
    price = models.DecimalField(
        max_digits=6, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )
    original_price = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(Decimal("0"))],
    )
    condition = models.CharField(max_length=4, choices=CONDITION_CHOICES, default="new") 
    quantity = models.PositiveIntegerField(default=0)
    image = models.ImageField(upload_to="games/", blank=True, null=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.title} ({self.platform}) - {self.condition}"

    def clean(self):
        if self.original_price is not None and self.price is not None:
            if self.original_price < self.price:
                raise ValidationError(
                    {"original_price": "Original price cannot be lower than the current price."}
                )

    @property
    def discount_percent(self):
        """Return the discount as a whole number, or 0 if there is none."""
        if self.original_price and self.original_price > self.price:
            return round((self.original_price - self.price) / self.original_price * 100)
        return 0