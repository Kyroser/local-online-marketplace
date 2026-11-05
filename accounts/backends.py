
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


def normalize_phone(value):
    value = value.strip()

    if value.startswith("0098"):
        value = "+" + value[2:]
    elif value.startswith("09") and len(value) == 11:
        value = "+98" + value[1:]
    elif value.startswith("98") and len(value) == 12:
        value = "+" + value

    if re.fullmatch(r"\+989\d{9}", value):
        return value

    return None


class EmailOrPhoneBackend(ModelBackend):
    def authenticate(
        self,
        request,
        username=None,
        password=None,
        **kwargs,
    ):
        User = get_user_model()
        identifier = username or kwargs.get("login_id")

        if not identifier or not password:
            return None

        identifier = identifier.strip()
        query = Q(login_id__iexact=identifier)

        if "@" in identifier:
            query |= Q(email__iexact=identifier.lower())
        else:
            phone = normalize_phone(identifier)
            if phone:
                query |= Q(phone=phone)

        try:
            user = User.objects.get(query)
        except (User.DoesNotExist, User.MultipleObjectsReturned):
            User().set_password(password)
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user

        return None
