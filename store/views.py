from urllib.parse import urlencode

from django.core.paginator import Paginator
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_safe
from .models import Game

GAMES_PER_PAGE = 12


@require_safe
def index(request):
    games = Game.objects.select_related("platform").order_by("title")

    query = request.GET.get("q", "").strip()
    platform = request.GET.get("platform", "").strip()
    condition = request.GET.get("condition", "").strip()

    if query:
        games = games.filter(title__icontains=query)
    if platform:
        games = games.filter(platform__name__icontains=platform)
    if condition in dict(Game.CONDITION_CHOICES):
        games = games.filter(condition=condition)

    base_params = urlencode(
        {k: v for k, v in {"q": query, "platform": platform}.items() if v}
    )

    page_obj = Paginator(games, GAMES_PER_PAGE).get_page(request.GET.get("page"))

    context = {
        "games": page_obj,
        "page_obj": page_obj,
        "total": page_obj.paginator.count,
        "query": query,
        "platform": platform,
        "condition": condition,
        "base_params": base_params,
        "page_params": "&".join(
            part
            for part in (base_params, f"condition={condition}" if condition in dict(Game.CONDITION_CHOICES) else "")
            if part
        ),
    }
    return render(request, "store/index.html", context)


@require_safe
def detail(request, game_id):
    game = get_object_or_404(Game.objects.select_related("platform"), pk=game_id)
    return render(request, "store/detail.html", {"game": game})