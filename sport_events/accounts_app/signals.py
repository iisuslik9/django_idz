
from django.contrib.auth.models import Group
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import User


@receiver(post_save, sender=User)
def sync_organizer_group(sender, instance, **kwargs):
    group = Group.objects.filter(name="organizer").first()

    if instance.role == User.Role.ORGANIZER and instance.is_approved:
        group = group or Group.objects.create(name="organizer")
        instance.groups.add(group)
    elif group:
        instance.groups.remove(group)
