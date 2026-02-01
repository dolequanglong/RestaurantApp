from flask_admin import Admin, BaseView, expose, AdminIndexView
from flask_admin.contrib.sqla import ModelView
from flask_admin.theme import Bootstrap4Theme
from flask_login import logout_user, current_user
from flask import redirect, request, flash
from wtforms import ValidationError, FileField
import cloudinary.uploader

from __init__ import app, db
from models import Category, Product, User, UserRole
from dao import stats_revenue_by_product, stats_total_revenue

class AuthenticatedModelView(ModelView):
    def is_accessible(self):
        return current_user.is_authenticated and current_user.user_role == UserRole.ADMIN

class CategoryView(AuthenticatedModelView):
    column_display_pk = True
    column_list = ['name', 'products']
    column_labels = {'name': 'Tên danh mục', 'products': 'Số lượng món'}

    def _list_thumbnail(view, context, model, name):
        return len(model.products)

    column_formatters = {
        'products': _list_thumbnail
    }

class ProductView(AuthenticatedModelView):
    column_display_pk = True
    column_list = ['id', 'name', 'price', 'category', 'active', 'image']
    column_searchable_list = ['name']
    column_filters = ['category', 'price']
    column_labels = {'name': 'Tên món', 'price': 'Giá', 'category': 'Danh mục', 'active': 'Đang bán', 'image': 'Ảnh'}
    form_columns = ['id', 'name', 'price', 'category', 'image', 'description', 'active']

    form_overrides = {
        'image': FileField
    }

    def on_model_change(self, form, model, is_created):
        if model.price <= 0:
            flash('⚠️ CẢNH BÁO: Giá món ăn phải lớn hơn 0 VNĐ!', 'error')
            raise ValidationError('Giá không hợp lệ')

        # Logic kiểm tra trùng ID
        # existing_prod_id = Product.query.filter(Product.id == model.id).first()
        # if existing_prod_id:
        #     flash(f'⚠️ CẢNH BÁO: Mã món ăn "{model.id}" đã tồn tại! Vui lòng chọn mã khác', 'error')
        #     raise ValidationError('Trùng mã món ăn')

        existing_prod_name = Product.query.filter(Product.name == model.name, Product.id != model.id).first()
        if existing_prod_name:
            flash(f'⚠️ CẢNH BÁO: Món "{model.name}" đã tồn tại! Vui lòng chọn tên khác.', 'error')
            raise ValidationError('Trùng tên món ăn')

        if request.files.get('image'):
            try:
                file_to_upload = request.files['image']
                if file_to_upload.filename:
                    res = cloudinary.uploader.upload(file_to_upload)
                    model.image = res['secure_url']
            except Exception as ex:
                flash(f'Lỗi upload ảnh lên Cloud: {str(ex)}', 'error')

        return super().on_model_change(form, model, is_created)

class MyAdminIndexView(AdminIndexView):
    @expose('/')
    def index(self):
        stats = {
            'products': Product.query.count(),
            'categories': Category.query.count(),
            'users': User.query.count()
        }
        return self.render('admin/index.html', stats=stats)

class StatsView(BaseView):
    @expose('/')
    def index(self):
        date = request.args.get('date')
        month = request.args.get('month')
        year = request.args.get('year', 2025)

        stats = stats_revenue_by_product(year=year, month=month, date=date)
        total = stats_total_revenue(year=year, month=month, date=date)

        return self.render('admin/stats.html', stats=stats, total=total)

    def is_accessible(self):
        return current_user.is_authenticated and current_user.user_role == UserRole.ADMIN

class LogoutView(BaseView):
    @expose('/')
    def index(self):
        logout_user()
        return redirect('/login')

    def is_accessible(self):
        return current_user.is_authenticated

class HomeView(BaseView):
    @expose('/')
    def index(self):
        return redirect('/')

admin = Admin(app=app,
              name='QUẢN TRỊ HỆ THỐNG NHÀ HÀNG',
              theme=Bootstrap4Theme(),
              index_view=MyAdminIndexView())

admin.add_view(CategoryView(Category, db.session, name='Danh mục'))
admin.add_view(ProductView(Product, db.session, name='Món ăn'))
admin.add_view(StatsView(name="Báo cáo doanh thu", endpoint='stats'))
admin.add_view(HomeView(name='Trang chủ', endpoint='home'))
admin.add_view(LogoutView(name='Đăng xuất'))