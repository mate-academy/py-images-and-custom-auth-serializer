from django.urls import include, path
from rest_framework import routers

from cinema.views import (
    ActorViewSet,
    CinemaHallViewSet,
    GenreViewSet,
    MovieSessionViewSet,
    MovieUploadImageView,  # або ваш ViewSet / view
    MovieViewSet,
    OrderViewSet,
)

router = routers.DefaultRouter()
router.register("genres", GenreViewSet)
router.register("actors", ActorViewSet)
router.register("cinema_halls", CinemaHallViewSet)
router.register("movies", MovieViewSet)
router.register("movie_sessions", MovieSessionViewSet)
router.register("orders", OrderViewSet)

app_name = "cinema"

urlpatterns = [
    path("", include(router.urls)),
    path(
        "upload-image/",
        MovieUploadImageView.as_view(),
        name="movie-upload-image",
    ),
]
