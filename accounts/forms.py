"""用户模块表单：注册与个人资料修改。"""
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class RegisterForm(UserCreationForm):
    """注册表单：基于 UserCreationForm，附带手机号并校验密码一致性。"""

    phone = forms.CharField(
        label='联系电话',
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '选填，方便维修人员联系你',
        }),
    )

    class Meta:
        model = User
        fields = ('username', 'phone', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('username', 'email'):
            self.fields[name].widget.attrs.update({'class': 'form-control',
                                                   'placeholder': self.fields[name].label})
        self.fields['username'].help_text = ''
        self.fields['email'].label = '邮箱'
        self.fields['email'].widget.attrs['placeholder'] = '选填，用于接收通知'
        self.fields['password1'].widget.attrs.update(
            {'class': 'form-control', 'placeholder': '至少 8 位，不能是纯数字'})
        self.fields['password2'].widget.attrs.update(
            {'class': 'form-control', 'placeholder': '再次输入相同密码'})

    def save(self, commit=True):
        user = super().save(commit=False)
        user.phone = self.cleaned_data['phone']
        # 新注册用户一律为普通用户，管理员由后台/命令行授予，防止越权注册
        user.role = User.Role.USER
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    """登录表单：统一 Bootstrap 样式并显示中文错误。"""

    error_messages = {
        'invalid_login': '用户名或密码不正确，请重新输入。',
        'inactive': '该账号已被停用，请联系管理员。',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update(
            {'class': 'form-control', 'placeholder': '用户名'})
        self.fields['password'].widget.attrs.update(
            {'class': 'form-control', 'placeholder': '密码'})


class ProfileForm(forms.ModelForm):
    """个人资料修改表单。"""

    class Meta:
        model = User
        fields = ('phone', 'email')
        labels = {'phone': '联系电话', 'email': '邮箱'}
        widgets = {
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }
