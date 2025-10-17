import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

class CustomPasswordValidator:
    def validate(self, password, user=None):
        if not re.search(r'\d', password):
            raise ValidationError(_("Пароль должен содержать хотя бы одну цифру."), code='password_no_number')
        if not re.search(r'[A-Z]', password):
            raise ValidationError(_("Пароль должен содержать хотя бы одну заглавную букву."), code='password_no_upper')
        if not re.search(r'[a-z]', password):
            raise ValidationError(_("Пароль должен содержать хотя бы одну строчную букву."), code='password_no_lower')

    def get_help_text(self):
        return _("Пароль должен содержать хотя бы одну цифру, одну заглавную и одну строчную букву.")
