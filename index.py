from flask import render_template, request, jsonify, redirect, url_for
from __init__ import app, login_manager
from flask_login import login_user, logout_user, login_required, current_user
import dao
import math
import cloudinary.uploader
from models import UserRole

try:
    from admin import *
except ImportError:
    pass

@login_manager.user_loader
def load_user(user_id):
    return dao.get_user_by_id(user_id)

@app.route("/login", methods=['GET', 'POST'])
def login_process():
    err_msg = ""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = dao.auth_user(username, password)
        if user:
            login_user(user)

            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)

            if user.user_role.name == 'KITCHEN':
                return redirect('/kitchen')

            return redirect('/')
        else:
            err_msg = "Sai tên đăng nhập hoặc mật khẩu!"

    return render_template('login.html', err_msg=err_msg)

@app.route("/logout")
def logout_process():
    logout_user()
    return redirect('/login')

@app.route("/")
@login_required
def index():
    if current_user.user_role.name == 'KITCHEN':
        return redirect('/kitchen')

    page = request.args.get('page', 1, type=int)
    page_size = app.config.get('PAGE_SIZE', 9)

    q = request.args.get('q')
    desk_q = request.args.get('desk_q')
    category_id = request.args.get('category_id')
    status = request.args.get('status')

    current_desk_id = request.args.get('desk_id')
    if current_desk_id:
        try:
            current_desk_id = int(current_desk_id)
        except:
            current_desk_id = None

    cats = dao.load_categories()
    products, total_count = dao.load_products(q, category_id, page=page, page_size=page_size)
    total_pages = math.ceil(total_count / page_size)
    desks = dao.load_desks(desk_q, status)

    cart_items = []
    total_amount = 0
    receipt = None

    if current_desk_id:
        cart_items = dao.get_cart_grouped(current_desk_id)
        if hasattr(dao, 'get_receipt_total'):
            total_amount = dao.get_receipt_total(current_desk_id)

        all_active_receipts = dao.get_active_receipts()
        for r in all_active_receipts:
            if r['desk_id'] == current_desk_id:
                receipt = {'id': r['receipt_id']}
                break

    return render_template("order.html",
                           categories=cats,
                           products=products,
                           tables=desks,
                           cart_items=cart_items,
                           current_table_id=current_desk_id,
                           total_amount=total_amount,
                           receipt=receipt,
                           q=q, desk_q=desk_q, category_id=category_id, status=status,
                           current_page=page,
                           total_pages=total_pages)

@app.route("/kitchen")
@login_required
def kitchen_ui():
    if current_user.user_role.name not in ['ADMIN', 'KITCHEN']:
        return redirect("/")
    return render_template("kitchen.html")

@app.route("/cashier")
@login_required
def cashier_ui():
    if current_user.user_role.name not in ['ADMIN', 'CASHIER']:
        return redirect("/")
    return render_template("cashier.html")

@app.route("/history")
@login_required
def history_ui():
    if current_user.user_role.name not in ['ADMIN', 'CASHIER']:
        return redirect("/")
    receipts = dao.get_paid_receipts()
    return render_template("history.html", receipts=receipts)

@app.route("/profile")
@login_required
def profile_ui():
    return render_template("profile.html")

@app.route("/help")
def help_ui():
    return render_template("help.html")

@app.route("/api/add-to-cart", methods=['POST'])
def add_to_cart_api():
    try:
        data = request.json
        user_id = current_user.id if current_user.is_authenticated else 1

        dao.add_receipt_detail(
            data.get('desk_id'),
            data.get('product_id'),
            user_id=user_id
        )
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route("/api/update-quantity", methods=['POST'])
def update_quantity_api():
    data = request.json
    success, msg = dao.update_quantity(
        data.get('desk_id'),
        data.get('product_id'),
        data.get('change')
    )
    return jsonify({'success': success, 'message': msg})

@app.route("/api/delete-item", methods=['POST'])
def delete_item_api():
    data = request.json
    success, msg = dao.delete_receipt_detail(
        data.get('desk_id'),
        data.get('product_id')
    )
    return jsonify({'success': success, 'message': msg})

@app.route("/api/update-note", methods=['POST'])
def update_note_api():
    data = request.json
    success = dao.update_note(
        data.get('desk_id'),
        data.get('product_id'),
        data.get('note')
    )
    return jsonify({'success': success})

@app.route("/api/send-order", methods=['POST'])
def send_order_api():
    if dao.send_order_to_kitchen(request.json.get('desk_id')):
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'Không có món mới để gửi!'})

@app.route("/api/check-order-change", methods=['POST'])
def check_order_change_api():
    desk_id = request.json.get('desk_id')
    current_hash = request.json.get('current_hash')

    latest_hash = dao.get_desk_order_status_hash(desk_id)
    has_change = (current_hash != latest_hash)

    return jsonify({'changed': has_change, 'new_hash': latest_hash})

@app.route("/api/kitchen/orders")
def get_kitchen_orders_api():
    data = dao.get_kitchen_orders()
    return jsonify(data)

@app.route("/api/kitchen/update-status", methods=['POST'])
def kitchen_update_status_api():
    data = request.json
    success = dao.update_dish_status_manual(
        data.get('desk_id'),
        data.get('product_id'),
        data.get('status')
    )
    return jsonify({'success': success})

@app.route("/api/kitchen-tick", methods=['POST'])
def kitchen_tick_api():
    try:
        unread_count = dao.get_global_unread_count()
        return jsonify({'changed': False, 'message': 'Polling', 'unread_count': unread_count})
    except Exception as e:
        return jsonify({'changed': False, 'message': str(e), 'unread_count': 0})

@app.route("/api/get-notifications", methods=['POST'])
def get_notifications_api():
    notis = dao.get_global_notifications()
    data = []
    for n in notis:
        data.append({
            'content': n['content'],
            'time': n['created_date'].strftime("%H:%M"),
            'is_read': n['is_read']
        })
    dao.mark_all_read()
    return jsonify({'success': True, 'notifications': data})

@app.route("/api/request-payment", methods=['POST'])
def request_payment_api():
    success, msg = dao.request_payment(request.json.get('desk_id'))
    return jsonify({'success': success, 'message': msg})

@app.route("/api/cashier/queue")
def get_cashier_queue_api():
    data = dao.get_active_receipts()
    return jsonify(data)

@app.route("/api/get-bill", methods=['POST'])
def get_bill_api():
    try:
        desk_id = request.json.get('desk_id')
        data = dao.get_bill_info(desk_id)
        if data:
            return jsonify({'success': True, 'bill': data})
        return jsonify({'success': False, 'message': 'Không tìm thấy hóa đơn hoặc bàn trống'})
    except Exception as e:
        print(f"Lỗi Get Bill: {e}")
        return jsonify({'success': False, 'message': str(e)})

@app.route("/api/pay", methods=['POST'])
def pay_api():
    data = request.json
    success, msg = dao.pay_receipt(
        desk_id=data.get('desk_id'),
        method_str=data.get('method'),
        discount_percent=data.get('discount', 0)
    )
    return jsonify({'success': success, 'message': msg})

@app.route("/admin/users")
@login_required
def admin_users():
    if current_user.user_role != UserRole.ADMIN:
        return redirect('/')

    users = dao.get_all_users()
    return render_template('admin/users.html', users=users)

@app.route("/api/admin/users/add", methods=['POST'])
@login_required
def add_new_user():
    if current_user.user_role != UserRole.ADMIN:
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'})

    try:
        name = request.form.get('name')
        username = request.form.get('username')
        password = request.form.get('password')
        role_str = request.form.get('role')
        role_enum = UserRole[role_str]

        avatar_url = None
        avatar_file = request.files.get('avatar')
        if avatar_file:
            res = cloudinary.uploader.upload(avatar_file)
            avatar_url = res['secure_url']

        dao.add_user(name=name,
                     username=username,
                     password=password,
                     role=role_enum,
                     avatar=avatar_url)

        return jsonify({'success': True})
    except Exception as ex:
        return jsonify({'success': False, 'message': str(ex)})

@app.route("/api/admin/users/delete/<int:user_id>", methods=['POST'])
@login_required
def delete_user_api(user_id):
    if current_user.user_role != UserRole.ADMIN:
        return jsonify({'success': False, 'message': 'Không có quyền truy cập'})

    if current_user.id == user_id:
        return jsonify({'success': False, 'message': 'Không thể xóa tài khoản đang đăng nhập!'})

    if dao.delete_user(user_id):
        return jsonify({'success': True})
    else:
        return jsonify({'success': False, 'message': 'Lỗi khi xóa người dùng'})

@app.route("/api/admin/stats-data", methods=['POST'])
def admin_stats_data_api():
    month = request.json.get('month')
    year = request.json.get('year')

    data = dao.stats_revenue_by_product(month, year)
    total = dao.stats_total_revenue(month, year)

    labels = []
    values = []
    for name, revenue in data:
        labels.append(name)
        values.append(float(revenue))

    return jsonify({
        'success': True,
        'labels': labels,
        'values': values,
        'total_revenue': total
    })

@app.route("/api/desk/switch", methods=['POST'])
def switch_desk_api():
    data = request.json
    success, msg = dao.switch_desk(data.get('current_id'), data.get('target_id'))
    return jsonify({'success': success, 'message': msg})

@app.route("/api/desk/merge", methods=['POST'])
def merge_desk_api():
    data = request.json
    success, msg = dao.merge_desks(data.get('source_id'), data.get('target_id'))
    return jsonify({'success': success, 'message': msg})

if __name__ == '__main__':
    app.run(debug=True)