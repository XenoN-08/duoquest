from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import UserProfile

class DuoQuestRegistrationForm(UserCreationForm):
    """
    Форма регистрации пользователя DuoQuest на базе стандартной UserCreationForm.
    Дополнена полями email, игровой платформы и Discord-тега.
    Обеспечивает валидацию уникальности email и соответствия пароля.
    """
    email = forms.EmailField(
        required=True,
        label='Электронная почта (Email)',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'gamer@duoquest.gg'})
    )
    platform = forms.ChoiceField(
        choices=UserProfile.PLATFORM_CHOICES,
        required=False,
        label='Игровая платформа',
        initial='PC',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    discord_tag = forms.CharField(
        max_length=50,
        required=False,
        label='Discord Tag',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Gamer#1234'})
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')

    def clean_email(self):
        """
        Метод clean_email() проверяет, зарегистрирован ли указанный email.
        При обнаружении дубликата выводится ошибка, и регистрация не выполняется.
        """
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Пользователь с такой электронной почтой уже зарегистрирован!')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            profile, _ = UserProfile.objects.get_or_create(user=user)
            if self.cleaned_data.get('platform'):
                profile.platform = self.cleaned_data['platform']
            if self.cleaned_data.get('discord_tag'):
                profile.discord_tag = self.cleaned_data['discord_tag']
            profile.coins = 1500
            profile.crystals = 50
            profile.save()
        return user


class DuoQuestLoginForm(AuthenticationForm):
    """
    Форма аутентификации пользователя DuoQuest на базе AuthenticationForm.
    Поддерживает вход по логину или email и выводит понятные сообщения об ошибках.
    """
    error_messages = {
        'invalid_login': 'Неверный логин/email или пароль. Проверьте введённые данные.',
        'inactive': 'Этот аккаунт ещё не активирован. Перейдите по ссылке активации.',
    }

    username = forms.CharField(
        label='Логин или Email',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Логин или email'})
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Ваш пароль'})
    )

    def clean(self):
        raw_login = (self.cleaned_data.get('username') or '').strip()
        if '@' in raw_login:
            matched_user = User.objects.filter(email__iexact=raw_login).first()
            if matched_user:
                self.cleaned_data['username'] = matched_user.username
        else:
            matched_user = User.objects.filter(username__iexact=raw_login).first()
            if matched_user:
                self.cleaned_data['username'] = matched_user.username
        return super().clean()
