"""报修模块视图：工单增删改查、派单、留言、数据图表与 Excel 导出。"""
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

import openpyxl
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .forms import RepairCommentForm, RepairForm, RepairStatusForm
from .models import RepairRequest

# ────────────────────────── 工具函数 ──────────────────────────


def can_manage(repair: RepairRequest, user) -> bool:
    """判断用户能否管理工单：管理员可管全部，报修人可管自己的。"""
    return user.is_authenticated and (user.is_manager or repair.reporter_id == user.id)


# ────────────────────────── 首页与列表 ──────────────────────────


def home_view(request):
    """平台首页：平台概况统计 + 最新报修动态。"""
    total = RepairRequest.objects.count()
    resolved = RepairRequest.objects.filter(
        status__in=(RepairRequest.Status.RESOLVED, RepairRequest.Status.CLOSED)).count()
    context = {
        'total': total,
        'pending': RepairRequest.objects.filter(status=RepairRequest.Status.PENDING).count(),
        'processing': RepairRequest.objects.filter(
            status=RepairRequest.Status.PROCESSING).count(),
        'resolved': resolved,
        'resolve_rate': round(resolved / total * 100, 1) if total else 0,
        'latest_repairs': RepairRequest.objects.all()[:6],
    }
    return render(request, 'repairs/home.html', context)


@login_required
def repair_list(request):
    """工单列表：关键字搜索 + 状态/类别筛选 + 分页。

    管理员可查看全部工单，普通用户默认只看自己的报修，
    可勾选“查看全部”浏览社区公开工单（不含敏感操作）。
    """
    queryset = RepairRequest.objects.select_related('reporter', 'handler')

    # 权限区分：普通用户默认只看自己的工单
    show_all = request.user.is_manager or request.GET.get('scope') == 'all'
    if not request.user.is_manager:
        queryset = queryset if show_all else queryset.filter(reporter=request.user)

    keyword = request.GET.get('q', '').strip()
    if keyword:
        queryset = queryset.filter(
            Q(title__icontains=keyword)
            | Q(description__icontains=keyword)
            | Q(location__icontains=keyword)
        )

    status = request.GET.get('status')
    if status in RepairRequest.Status.values:
        queryset = queryset.filter(status=status)

    category = request.GET.get('category')
    if category in RepairRequest.Category.values:
        queryset = queryset.filter(category=category)

    mine = request.GET.get('mine')
    if mine == '1':
        queryset = queryset.filter(reporter=request.user)

    paginator = Paginator(queryset, 8)  # 每页 8 条
    page_obj = paginator.get_page(request.GET.get('page'))

    query_params = request.GET.copy()
    query_params.pop('page', None)

    return render(request, 'repairs/repair_list.html', {
        'page_obj': page_obj,
        'keyword': keyword,
        'status': status or '',
        'category': category or '',
        'mine': mine == '1',
        'show_all': show_all,
        'query_string': query_params.urlencode(),
        'status_choices': RepairRequest.Status.choices,
        'category_choices': RepairRequest.Category.choices,
    })


@login_required
def repair_detail(request, pk):
    """工单详情：问题描述、流转信息、留言与派单表单。"""
    repair = get_object_or_404(
        RepairRequest.objects.select_related('reporter', 'handler'), pk=pk)

    status_form = None
    if request.user.is_manager:
        # 管理员附带派单表单，用于就地修改状态/优先级/处理人
        status_form = RepairStatusForm(initial={
            'status': repair.status,
            'priority': repair.priority,
            'handler': repair.handler,
        })

    return render(request, 'repairs/repair_detail.html', {
        'repair': repair,
        'comments': repair.comments.select_related('author'),
        'comment_form': RepairCommentForm(),
        'can_manage': can_manage(repair, request.user),
        # 报修人仅在“待处理”阶段可修改/删除，管理员不受限
        'can_edit': can_manage(repair, request.user) and (
            request.user.is_manager or repair.can_edit),
        'is_manager': request.user.is_manager,
        'status_form': status_form,
    })


# ────────────────────────── 工单 CRUD ──────────────────────────


@login_required
def repair_create(request):
    """提交报修：登录用户均可发起。"""
    if request.method == 'POST':
        form = RepairForm(request.POST, request.FILES)
        if form.is_valid():
            repair = form.save(commit=False)
            repair.reporter = request.user  # 报修人自动关联当前用户
            repair.save()
            messages.success(request, '报修提交成功，我们会尽快安排处理！')
            return redirect('repairs:detail', pk=repair.pk)
        messages.error(request, '提交失败，请检查填写内容。')
    else:
        form = RepairForm()
    return render(request, 'repairs/repair_form.html', {
        'form': form, 'title': '提交报修',
    })


@login_required
def repair_update(request, pk):
    """修改报修：报修人仅能在“待处理”阶段修改，管理员不受限。"""
    repair = get_object_or_404(RepairRequest, pk=pk)
    if not can_manage(repair, request.user):
        messages.error(request, '你无权修改该工单。')
        return redirect('repairs:detail', pk=repair.pk)
    if not request.user.is_manager and not repair.can_edit:
        messages.warning(request, '工单已进入处理流程，如需修改请留言联系管理员。')
        return redirect('repairs:detail', pk=repair.pk)

    if request.method == 'POST':
        form = RepairForm(request.POST, request.FILES, instance=repair)
        if form.is_valid():
            form.save()
            messages.success(request, '报修信息已更新。')
            return redirect('repairs:detail', pk=repair.pk)
    else:
        form = RepairForm(instance=repair)
    return render(request, 'repairs/repair_form.html', {
        'form': form, 'title': '修改报修', 'repair': repair,
    })


@login_required
@require_POST  # 删除必须 POST，避免 GET 链接被爬虫/预取误触发
def repair_delete(request, pk):
    """删除报修：管理员可删全部，报修人仅可删除自己“待处理”的工单。"""
    repair = get_object_or_404(RepairRequest, pk=pk)
    if not can_manage(repair, request.user):
        messages.error(request, '你无权删除该工单。')
        return redirect('repairs:detail', pk=repair.pk)
    if not request.user.is_manager and not repair.can_edit:
        messages.warning(request, '工单已进入处理流程，不能删除，如需取消请留言联系管理员。')
        return redirect('repairs:detail', pk=repair.pk)
    repair.delete()
    messages.success(request, f'工单《{repair.title}》已删除。')
    return redirect('repairs:list')


# ────────────────────────── 派单与留言 ──────────────────────────


@login_required
@require_POST
def repair_status(request, pk):
    """管理员派单：更新状态、紧急程度与处理人。"""
    repair = get_object_or_404(RepairRequest, pk=pk)
    if not request.user.is_manager:
        messages.error(request, '仅管理员可以进行派单操作。')
        return redirect('repairs:detail', pk=repair.pk)

    form = RepairStatusForm(request.POST)
    if form.is_valid():
        repair.status = form.cleaned_data['status']
        repair.priority = form.cleaned_data['priority']
        repair.handler = form.cleaned_data['handler']
        repair.save(update_fields=['status', 'priority', 'handler', 'updated_at',
                                   'resolved_at'])
        messages.success(request, '工单已更新。')
    else:
        messages.error(request, '派单信息不合法，请重新提交。')
    return redirect('repairs:detail', pk=repair.pk)


@login_required
@require_POST
def comment_add(request, pk):
    """在工单下添加进展留言：仅报修人本人或管理员可留言。"""
    repair = get_object_or_404(RepairRequest, pk=pk)
    if not can_manage(repair, request.user):
        messages.error(request, '你无权在该工单下留言。')
        return redirect('repairs:detail', pk=repair.pk)
    form = RepairCommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.repair = repair
        comment.author = request.user
        comment.save()
        messages.success(request, '留言已发布。')
    else:
        messages.error(request, '留言内容不能为空或超过 500 字。')
    return redirect('repairs:detail', pk=repair.pk)


# ────────────────────────── 拓展功能：图表与导出 ──────────────────────────


@login_required
def dashboard_view(request):
    """数据看板：状态分布、类别分布、近 7 天趋势（Chart.js）。"""
    queryset = RepairRequest.objects.all()
    if not request.user.is_manager:  # 普通用户看板只统计自己的数据
        queryset = queryset.filter(reporter=request.user)

    status_dist = list(queryset.values('status').annotate(n=Count('id')))
    category_dist = list(queryset.values('category').annotate(n=Count('id')))

    today = timezone.localdate()
    start_day = today - timezone.timedelta(days=6)
    daily = (queryset.filter(created_at__date__gte=start_day)
             .annotate(day=TruncDate('created_at'))
             .values('day').annotate(n=Count('id')).order_by('day'))
    daily_map = {item['day'].isoformat(): item['n'] for item in daily}
    trend_days = [(start_day + timezone.timedelta(days=i)).isoformat()
                  for i in range(7)]
    trend_counts = [daily_map.get(day, 0) for day in trend_days]

    def to_labels(dist, choices, key):
        """把聚合结果按枚举定义顺序翻译成 [(中文标签, 数量)]。"""
        label_map = dict(choices)
        order = {value: index for index, (value, _) in enumerate(choices)}
        ordered = sorted(dist, key=lambda item: order.get(item[key], len(order)))
        return [(label_map.get(item[key], '未知'), item['n']) for item in ordered]

    charts = {
        'status': {
            'labels': [x[0] for x in to_labels(status_dist,
                                               RepairRequest.Status.choices,
                                               'status')],
            'data': [x[1] for x in to_labels(status_dist,
                                             RepairRequest.Status.choices,
                                             'status')],
        },
        'category': {
            'labels': [x[0] for x in to_labels(category_dist,
                                               RepairRequest.Category.choices,
                                               'category')],
            'data': [x[1] for x in to_labels(category_dist,
                                             RepairRequest.Category.choices,
                                             'category')],
        },
        'trend': {'labels': trend_days, 'data': trend_counts},
    }
    total = queryset.count()
    resolved = queryset.filter(
        status__in=(RepairRequest.Status.RESOLVED, RepairRequest.Status.CLOSED)).count()

    return render(request, 'repairs/dashboard.html', {
        'charts_json': json.dumps(charts, ensure_ascii=False),
        'total': total,
        'resolved': resolved,
        'resolve_rate': round(resolved / total * 100, 1) if total else 0,
        'is_manager': request.user.is_manager,
    })


@login_required
def export_excel(request):
    """导出 Excel：管理员导出全部工单，普通用户仅导出自己的。

    使用 openpyxl 生成带表头样式的 xlsx 文件，流式返回下载。
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = '报修工单'

    headers = ['编号', '标题', '类别', '地点', '问题描述', '状态', '紧急程度',
               '报修人', '处理人', '提交时间', '更新时间', '解决时间']
    header_fill = PatternFill('solid', fgColor='2563EB')
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = header_fill
        ws.column_dimensions[get_column_letter(col)].width = 18

    queryset = RepairRequest.objects.select_related('reporter', 'handler')
    if not request.user.is_manager:
        queryset = queryset.filter(reporter=request.user)

    for row, repair in enumerate(queryset, start=2):
        ws.cell(row=row, column=1, value=repair.pk)
        ws.cell(row=row, column=2, value=repair.title)
        ws.cell(row=row, column=3, value=repair.get_category_display())
        ws.cell(row=row, column=4, value=repair.location)
        ws.cell(row=row, column=5, value=repair.description)
        ws.cell(row=row, column=6, value=repair.get_status_display())
        ws.cell(row=row, column=7, value=repair.get_priority_display())
        ws.cell(row=row, column=8, value=repair.reporter.username)
        ws.cell(row=row, column=9, value=repair.handler.username if repair.handler else '')
        ws.cell(row=row, column=10,
                value=repair.created_at.strftime('%Y-%m-%d %H:%M'))
        ws.cell(row=row, column=11,
                value=repair.updated_at.strftime('%Y-%m-%d %H:%M'))
        ws.cell(row=row, column=12,
                value=repair.resolved_at.strftime('%Y-%m-%d %H:%M')
                if repair.resolved_at else '')

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    filename = f'repairs_{timezone.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response
