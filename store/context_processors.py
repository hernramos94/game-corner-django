from .models import Platform


def platforms(request):
    return {"nav_platforms": Platform.objects.all()}