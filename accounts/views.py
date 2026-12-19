"""用户模块视图：注册、登录、登出、个人中心。"""
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from repairs.models import RepairRequest

from .forms import LoginForm, ProfileForm, RegisterForm


def register_view(request):
    """用户注册：校验通过后自动登录并跳转首页。"""
    if request.user.is_authenticated:
        return redirect('repairs:home')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # 注册成功后直接登录，提升体验
            messages.success(request, f'注册成功，欢迎加入，{user.username}！')
            return redirect('repairs:home')
        messages.error(request, '注册失败，请检查表单中标红的字段。')
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    """用户登录：复用 Django 认证逻辑，仅定制展示与跳转。"""
    if request.user.is_authenticated:
        return redirect('repairs:home')

    next_url = request.GET.get('next') or request.POST.get('next') or ''
    if not url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()},
            require_https=request.is_secure()):
        next_url = ''

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, f'登录成功，欢迎回来，{form.get_user().username}！')
            return redirect(next_url or 'repairs:home')
    else:
        form = LoginForm()
    return render(request, 'accounts/login.html', {'form': form, 'next': next_url})


@login_required
def logout_view(request):
    """登出：仅接受 POST，防止链接被外部页面诱导触发 CSRF。"""
    if request.method == 'POST':
        logout(request)
        messages.info(request, '你已安全退出登录。')
    return redirect('accounts:login')


@login_required
def profile_view(request):
    """个人中心：资料修改 + 我的报修统计。"""
    my_repairs = RepairRequest.objects.filter(reporter=request.user)
    stats = {
        'total': my_repairs.count(),
        'pending': my_repairs.filter(status=RepairRequest.Status.PENDING).count(),
        'processing': my_repairs.filter(status=RepairRequest.Status.PROCESSING).count(),
        'resolved': my_repairs.filter(
            status__in=(RepairRequest.Status.RESOLVED, RepairRequest.Status.CLOSED)).count(),
    }
    recent = my_repairs.order_by('-created_at')[:5]

    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, '个人资料已更新。')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)

    return render(request, 'accounts/profile.html', {
        'form': form,
        'stats': stats,
        'recent_repairs': recent,
    })
