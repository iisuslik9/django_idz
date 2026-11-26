def is_organizer(request):
    if request.user.is_authenticated and request.user.role == "organizer":
        return {
            'is_organizer': request.user.groups.filter(name="organizer").exists()
        }
    return {'is_organizer': False}