"""报修模块表单：工单提交/修改、状态派单与留言。"""
from django import forms

from .models import RepairRequest, RepairComment


class RepairForm(forms.ModelForm):
    """报修工单表单：新建与编辑共用。"""

    class Meta:
        model = RepairRequest
        fields = ('title', 'category', 'location', 'description', 'image')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['image'].label = '现场照片（选填，jpg/png，≤5MB）'
        self.fields['image'].widget.attrs.update({'accept': 'image/jpeg,image/png'})
        placeholders = {
            'title': '简要描述报修问题，如“厨房水管漏水”',
            'location': '例如：3 栋 2 单元 501',
            'description': '请说明故障情况、影响范围等',
        }
        for name, placeholder in placeholders.items():
            self.fields[name].widget.attrs.setdefault('placeholder', placeholder)
        self.fields['description'].widget.attrs.setdefault('rows', 5)
        for name, field in self.fields.items():
            widget = field.widget
            css_class = 'form-select' if isinstance(
                widget, forms.Select) else 'form-control'
            widget.attrs.setdefault('class', css_class)

    def clean_image(self):
        """限制上传图片格式与大小，防止超大文件或非图片文件进入存储。"""
        image = self.cleaned_data.get('image')
        if image and image.size > 5 * 1024 * 1024:
            raise forms.ValidationError('图片不能超过 5MB，请压缩后重新上传。')
        if image and image.name.rsplit('.', 1)[-1].lower() not in ('jpg', 'jpeg', 'png'):
            raise forms.ValidationError('仅支持 jpg / png 格式的图片。')
        return image


class RepairStatusForm(forms.Form):
    """管理员派单表单：调整状态、紧急程度并指定处理人。"""

    status = forms.ChoiceField(
        label='工单状态', choices=RepairRequest.Status.choices,
        widget=forms.Select(attrs={'class': 'form-select'}))
    priority = forms.ChoiceField(
        label='紧急程度', choices=RepairRequest.Priority.choices,
        widget=forms.Select(attrs={'class': 'form-select'}))
    handler = forms.ModelChoiceField(
        label='处理人', queryset=None, required=False, empty_label='未指派',
        widget=forms.Select(attrs={'class': 'form-select'}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 处理人只从管理员（含超级用户）中挑选
        from accounts.models import User
        self.fields['handler'].queryset = User.objects.filter(
            role=User.Role.ADMIN) | User.objects.filter(is_superuser=True)


class RepairCommentForm(forms.ModelForm):
    """工单留言表单。"""

    class Meta:
        model = RepairComment
        fields = ('content',)
        labels = {'content': '进展留言'}
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 2,
                'placeholder': '补充说明问题细节或处理进展…',
            }),
        }
