import datetime
import re
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APIClient

from cinema.models import CinemaHall, Movie, MovieSession, Order

TEMP_MEDIA_ROOT = tempfile.mkdtemp()
IMAGE_NAME = re.compile(
    r"^uploads/movies/the-big-lebowski-[0-9a-f-]{36}\.jpg$"
)


def make_image() -> SimpleUploadedFile:
    image_file = tempfile.SpooledTemporaryFile()
    Image.new("RGB", (10, 10)).save(image_file, format="JPEG")
    image_file.seek(0)
    return SimpleUploadedFile(
        "poster.jpg", image_file.read(), content_type="image/jpeg"
    )


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class MovieImageTests(TestCase):
    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self) -> None:
        self.client = APIClient()
        self.admin = get_user_model().objects.create_superuser(
            "admin@cinema.com", "secret1"
        )
        self.user = get_user_model().objects.create_user(
            "user@cinema.com", "secret1"
        )
        self.movie = Movie.objects.create(
            title="The Big Lebowski", description="Dude", duration=117
        )
        hall = CinemaHall.objects.create(name="Blue", rows=5, seats_in_row=6)
        self.session = MovieSession.objects.create(
            show_time=timezone.make_aware(
                datetime.datetime(2026, 1, 2, 18)
            ),
            movie=self.movie,
            cinema_hall=hall,
        )
        self.upload_url = (
            f"/api/cinema/movies/{self.movie.id}/upload-image/"
        )

    def upload_as_admin(self) -> None:
        self.client.force_authenticate(self.admin)
        self.client.post(
            self.upload_url, {"image": make_image()}, format="multipart"
        )
        self.movie.refresh_from_db()

    def test_image_file_name_has_title_and_uuid(self) -> None:
        self.upload_as_admin()

        self.assertRegex(self.movie.image.name, IMAGE_NAME)

    def test_only_admin_can_upload_image(self) -> None:
        anonymous = self.client.post(
            self.upload_url, {"image": make_image()}, format="multipart"
        )
        self.client.force_authenticate(self.user)
        user = self.client.post(
            self.upload_url, {"image": make_image()}, format="multipart"
        )

        self.assertEqual(
            anonymous.status_code, status.HTTP_401_UNAUTHORIZED
        )
        self.assertEqual(user.status_code, status.HTTP_403_FORBIDDEN)
        self.movie.refresh_from_db()
        self.assertFalse(self.movie.image)

    def test_upload_without_image_is_rejected(self) -> None:
        self.client.force_authenticate(self.admin)

        response = self.client.post(self.upload_url, {}, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_image_url_on_movie_and_session_pages(self) -> None:
        self.upload_as_admin()
        image_url = f"http://testserver/media/{self.movie.image.name}"
        self.client.force_authenticate(self.user)

        movie_list = self.client.get("/api/cinema/movies/").data
        movie_detail = self.client.get(
            f"/api/cinema/movies/{self.movie.id}/"
        ).data
        session_list = self.client.get("/api/cinema/movie_sessions/").data
        session_detail = self.client.get(
            f"/api/cinema/movie_sessions/{self.session.id}/"
        ).data

        self.assertEqual(movie_list[0]["image"], image_url)
        self.assertEqual(movie_detail["image"], image_url)
        self.assertEqual(session_list[0]["movie_image"], image_url)
        self.assertEqual(session_detail["movie"]["image"], image_url)

    def test_movie_without_image_shows_null(self) -> None:
        self.client.force_authenticate(self.user)

        response = self.client.get("/api/cinema/movie_sessions/")

        self.assertIsNone(response.data[0]["movie_image"])

    def test_user_can_create_order(self) -> None:
        self.client.force_authenticate(self.user)

        response = self.client.post(
            "/api/cinema/orders/",
            {
                "tickets": [
                    {"row": 1, "seat": 1, "movie_session": self.session.id}
                ]
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Order.objects.get().user, self.user)
