from django.urls import path

from account.views import (
    contact_view,
    home_page,
    login_view,
    logout_view,
    main_page,
    search_view,
    signup_view,
    token_view,
)

urlpatterns = [
    path("", home_page, name="home"),
    path("signup", signup_view, name="signup"),
    path("login", login_view, name="login"),
    path("logout", logout_view, name="logout"),
    path("main", main_page, name="main"),
    path("search/", search_view, name="search"),
    path("token", token_view, name="token_view"),
    path("contact", contact_view, name="contact_view"),
]
