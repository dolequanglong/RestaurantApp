from models import Category, Product, Desk, Receipt, ReceiptDetail, KitchenStatus, User, PaymentMethod
from __init__ import db
import hashlib
import random
from datetime import datetime
from sqlalchemy import func, desc

_GLOBAL_NOTIFICATIONS = []
_NOTI_ID_COUNTER = 1

def load_categories():
    return Category.query.all()

def load_products(q=None, category_id=None, page=None, page_size=None):
    query = Product.query
    if q:
        query = query.filter(Product.name.contains(q))
    if category_id:
        query = query.filter(Product.category_id == category_id)

    total = query.count()

    if page and page_size:
        page = int(page)
        page_size = int(page_size)
        start = (page - 1) * page_size
        end = start + page_size
        query = query.slice(start, end)

    return query.all(), total

def load_desks(q=None, status=None):
    query = Desk.query
    if q: query = query.filter(Desk.name.contains(q))

    if status == 'occupied':
        query = query.filter(Desk.is_occupied == True)
    elif status == 'available':
        query = query.filter(Desk.is_occupied == False)

    return query.order_by(Desk.id).all()

def get_product_by_id(pid): return Product.query.get(pid)

def get_user_by_id(uid): return User.query.get(uid)

def add_receipt_detail(desk_id, product_id, quantity=1, user_id=1):
    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()

    if not receipt:
        receipt = Receipt(desk_id=desk_id, user_id=user_id)
        db.session.add(receipt)

        d = Desk.query.get(desk_id)
        d.is_occupied = True
        db.session.add(d)
        db.session.commit()

    prod = Product.query.get(product_id)
    if not prod:
        raise Exception("Sản phẩm không tồn tại!")

    detail = ReceiptDetail.query.filter_by(receipt_id=receipt.id, product_id=product_id,
                                           kitchen_status=KitchenStatus.WAITING).first()

    if detail:
        detail.quantity += quantity
    else:
        detail = ReceiptDetail(
            receipt_id=receipt.id,
            product_id=product_id,
            quantity=quantity,
            unit_price=prod.price,
            kitchen_status=KitchenStatus.WAITING
        )
        db.session.add(detail)

    db.session.commit()
    return True

def update_quantity(desk_id, product_id, change):
    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()
    if not receipt: return False, "Lỗi tìm hóa đơn"

    if change > 0:
        return add_receipt_detail(desk_id, product_id, change), "Đã thêm món"

    detail = ReceiptDetail.query.filter_by(
        receipt_id=receipt.id, product_id=product_id, kitchen_status=KitchenStatus.WAITING
    ).first()

    if not detail:
        detail = ReceiptDetail.query.filter_by(
            receipt_id=receipt.id, product_id=product_id, kitchen_status=KitchenStatus.PENDING
        ).first()

    if detail:
        if detail.kitchen_status == KitchenStatus.PENDING:
            print(f"⚠️ [HỦY MÓN] Bàn {desk_id} hủy {detail.product.name} (Đã gửi bếp)")

        detail.quantity += change

        if detail.quantity <= 0:
            db.session.delete(detail)

        db.session.commit()

        if ReceiptDetail.query.filter_by(receipt_id=receipt.id).count() == 0:
            db.session.delete(receipt)
            d = Desk.query.get(desk_id)
            d.is_occupied = False
            db.session.commit()

        return True, "Đã cập nhật số lượng"

    return False, "Không thể hủy món đang nấu (COOKING) hoặc đã xong (DONE)!"

def delete_receipt_detail(desk_id, product_id):
    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()
    if not receipt: return False, "Lỗi"

    detail = ReceiptDetail.query.filter(
        ReceiptDetail.receipt_id == receipt.id,
        ReceiptDetail.product_id == product_id,
        ReceiptDetail.kitchen_status.in_([KitchenStatus.PENDING, KitchenStatus.WAITING])
    ).first()

    if not detail: return False, "Không thể xóa (Món đang nấu hoặc đã xong)"

    db.session.delete(detail)
    db.session.commit()
    return True, "Đã xóa"

def send_order_to_kitchen(desk_id):
    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()
    if not receipt: return False

    items = ReceiptDetail.query.filter_by(receipt_id=receipt.id, kitchen_status=KitchenStatus.WAITING).all()
    if not items: return False

    for item in items:
        item.kitchen_status = KitchenStatus.PENDING

    db.session.commit()
    return True

def get_cart_grouped(desk_id):
    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()
    if not receipt: return []

    grouped = {}
    for d in receipt.details:
        pid = d.product_id
        if pid not in grouped:
            p = Product.query.get(pid)
            grouped[pid] = {
                'product_id': pid, 'name': p.name, 'price': d.unit_price,
                'total_quantity': 0,
                'waiting_qty': 0, 'pending_qty': 0, 'cooking_qty': 0, 'done_qty': 0,
                'note': d.note or ""
            }

        grouped[pid]['total_quantity'] += d.quantity

        s = d.kitchen_status
        if s == KitchenStatus.WAITING:
            grouped[pid]['waiting_qty'] += d.quantity
        elif s == KitchenStatus.PENDING:
            grouped[pid]['pending_qty'] += d.quantity
        elif s == KitchenStatus.COOKING:
            grouped[pid]['cooking_qty'] += d.quantity
        elif s == KitchenStatus.DONE:
            grouped[pid]['done_qty'] += d.quantity

        if d.kitchen_status == KitchenStatus.WAITING and d.note:
            grouped[pid]['note'] = d.note

    return list(grouped.values())

def get_receipt_total(desk_id):
    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()
    if not receipt: return 0
    return sum(d.quantity * d.unit_price for d in receipt.details)

def update_note(desk_id, product_id, note_text):
    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()
    if not receipt: return False

    detail = ReceiptDetail.query.filter_by(
        receipt_id=receipt.id,
        product_id=product_id,
        kitchen_status=KitchenStatus.WAITING
    ).first()

    if detail:
        detail.note = note_text
        db.session.commit()
        return True
    return False

def get_kitchen_orders():
    receipts = Receipt.query.filter_by(payment_status=False).all()
    kitchen_queue = []

    for r in receipts:
        details = ReceiptDetail.query.filter(
            ReceiptDetail.receipt_id == r.id,
            ReceiptDetail.kitchen_status.in_([KitchenStatus.PENDING, KitchenStatus.COOKING])
        ).all()

        if details:
            desk = Desk.query.get(r.desk_id)
            items = []
            for idx, d in enumerate(details):
                items.append({
                    'stt': idx + 1,
                    'product_id': d.product_id,
                    'product_name': d.product.name,
                    'quantity': d.quantity,
                    'status': d.kitchen_status.name,
                    'status_val': d.kitchen_status.value,
                    'note': d.note or ""
                })

            kitchen_queue.append({
                'desk_id': r.desk_id,
                'desk_name': desk.name,
                'order_time': r.created_date.strftime("%H:%M"),
                'items': items
            })

    return kitchen_queue

def update_dish_status_manual(desk_id, product_id, new_status_name):
    status_map = {
        'PENDING': KitchenStatus.PENDING,
        'COOKING': KitchenStatus.COOKING,
        'DONE': KitchenStatus.DONE
    }

    status_enum = status_map.get(new_status_name)
    if not status_enum: return False

    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()
    if receipt:
        detail = ReceiptDetail.query.filter_by(
            receipt_id=receipt.id,
            product_id=product_id
        ).filter(ReceiptDetail.kitchen_status != KitchenStatus.DONE).first()

        if detail:
            detail.kitchen_status = status_enum
            db.session.commit()

            if status_enum == KitchenStatus.DONE:
                d = Desk.query.get(desk_id)
                add_notification(f"{d.name}: Món {detail.product.name} đã hoàn tất!")

            return True
    return False

def get_desk_order_status_hash(desk_id):
    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()
    if not receipt: return "NO_ORDER"

    status_list = []
    details = ReceiptDetail.query.filter_by(receipt_id=receipt.id).order_by(ReceiptDetail.id).all()

    for d in details:
        status_list.append(f"{d.product_id}-{d.kitchen_status.name}-{d.quantity}")

    return "|".join(status_list)

def request_payment(desk_id):
    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()

    if not receipt: return False, "Bàn này đang trống!"
    if not receipt.details: return False, "Bàn chưa gọi món nào!"

    has_waiting = False
    for d in receipt.details:
        if d.kitchen_status == KitchenStatus.WAITING:
            has_waiting = True;
            break

    if has_waiting:
        return False, "⚠️ Còn món chưa gửi xuống Bếp! Vui lòng gửi món trước."

    if receipt.request_payment:
        return False, "Đã gửi yêu cầu rồi, vui lòng đợi Thu ngân!"

    receipt.request_payment = True
    db.session.commit()

    d = Desk.query.get(desk_id)
    add_notification(f"Bàn {d.name} yêu cầu thanh toán!")

    return True, "Đã gửi yêu cầu thanh toán thành công!"

def get_active_receipts():
    receipts = Receipt.query.filter_by(payment_status=False).all()

    data = []
    for r in receipts:
        d = Desk.query.get(r.desk_id)
        total = sum([dt.quantity * dt.unit_price for dt in r.details])

        data.append({
            'receipt_id': r.id,
            'desk_id': r.desk_id,
            'desk_name': d.name,
            'time': r.created_date.strftime("%H:%M"),
            'total': total,
            'is_requested': r.request_payment
        })

    data.sort(key=lambda x: x['is_requested'], reverse=True)

    return data

def get_bill_info(desk_id):
    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()
    if not receipt: return None

    desk = Desk.query.get(desk_id)
    user = User.query.get(receipt.user_id)

    details = []
    total_money = 0

    if receipt.details:
        for d in receipt.details:
            amount = d.quantity * d.unit_price
            total_money += amount
            prod_name = d.product.name if d.product else "Món đã xóa"

            details.append({
                'name': prod_name,
                'quantity': d.quantity,
                'price': d.unit_price,
                'amount': amount
            })

    return {
        'receipt_id': receipt.id,
        'created_date': receipt.created_date.strftime("%d/%m/%Y %H:%M"),
        'desk_name': desk.name if desk else f"Bàn {desk_id}",
        'staff_name': user.name if user else "N/A",
        'details': details,
        'total_money': total_money
    }

def pay_receipt(desk_id, method_str, discount_percent=0):
    receipt = Receipt.query.filter_by(desk_id=desk_id, payment_status=False).first()
    if not receipt: return False, "Không tìm thấy hóa đơn!"

    unfinished_items = []
    for d in receipt.details:
        if d.kitchen_status in [KitchenStatus.PENDING, KitchenStatus.COOKING]:
            unfinished_items.append(d.product.name)

    if unfinished_items:
        return False, f"⚠️ Không thể thanh toán! Các món sau chưa hoàn tất: {', '.join(unfinished_items)}"

    method_map = {'CASH': PaymentMethod.CASH, 'CARD': PaymentMethod.CARD, 'TRANSFER': PaymentMethod.TRANSFER}
    selected_method = method_map.get(method_str)

    subtotal = sum(d.quantity * d.unit_price for d in receipt.details)

    final_discount_percent = float(discount_percent)
    discount_amount = subtotal * (final_discount_percent / 100)

    after_discount = subtotal - discount_amount

    vat_percent = 10
    vat_amount = after_discount * (vat_percent / 100)

    final_total = after_discount + vat_amount

    receipt.total_price = final_total
    receipt.discount = final_discount_percent
    receipt.vat = vat_percent
    receipt.payment_status = True
    receipt.updated_date = datetime.now()
    receipt.request_payment = False

    if selected_method:
        receipt.payment_method = selected_method

    d = Desk.query.get(desk_id)
    d.is_occupied = False

    db.session.commit()
    return True, "Thanh toán thành công!"

def get_paid_receipts():
    return Receipt.query.filter_by(payment_status=True) \
        .order_by(Receipt.updated_date.desc()) \
        .limit(50).all()

def add_notification(content):
    global _NOTI_ID_COUNTER
    _GLOBAL_NOTIFICATIONS.insert(0, {
        'id': _NOTI_ID_COUNTER,
        'content': content,
        'created_date': datetime.now(),
        'is_read': False
    })
    _NOTI_ID_COUNTER += 1
    if len(_GLOBAL_NOTIFICATIONS) > 50:
        _GLOBAL_NOTIFICATIONS.pop()

def get_global_unread_count():
    count = 0
    for n in _GLOBAL_NOTIFICATIONS:
        if not n['is_read']: count += 1
    return count

def get_global_notifications(): return _GLOBAL_NOTIFICATIONS

def mark_all_read():
    for n in _GLOBAL_NOTIFICATIONS:
        n['is_read'] = True

def stats_revenue_by_product(year=None, month=None, date=None):
    query = db.session.query(Product.name, func.sum(ReceiptDetail.quantity * ReceiptDetail.unit_price)) \
        .join(ReceiptDetail, ReceiptDetail.product_id == Product.id) \
        .join(Receipt, ReceiptDetail.receipt_id == Receipt.id) \
        .filter(Receipt.payment_status == True)

    if date:
        query = query.filter(func.date(Receipt.created_date) == date)
    elif month and year:
        query = query.filter(func.extract('month', Receipt.created_date) == month) \
            .filter(func.extract('year', Receipt.created_date) == year)

    return query.group_by(Product.name).order_by(
        desc(func.sum(ReceiptDetail.quantity * ReceiptDetail.unit_price))).all()

def stats_total_revenue(year=None, month=None, date=None):
    query = db.session.query(func.sum(Receipt.total_price)) \
        .filter(Receipt.payment_status == True)

    if date:
        query = query.filter(func.date(Receipt.created_date) == date)
    elif month and year:
        query = query.filter(func.extract('month', Receipt.created_date) == month) \
            .filter(func.extract('year', Receipt.created_date) == year)

    return query.scalar() or 0

def get_all_users(): return User.query.all()

def add_user(name, username, password, role, avatar=None):
    password = str(hashlib.md5(password.strip().encode('utf-8')).hexdigest())

    if not avatar:
        avatar = 'https://placehold.co/150'

    u = User(name=name,
             username=username,
             password=password,
             user_role=role,
             avatar=avatar)

    db.session.add(u)
    db.session.commit()
    return u

def delete_user(user_id):
    u = User.query.get(user_id)
    if u:
        db.session.delete(u)
        db.session.commit()
        return True
    return False

def auth_user(u, p):
    return User.query.filter(User.username == u.strip(),
                             User.password == hashlib.md5(p.encode('utf-8')).hexdigest()).first()


def switch_desk(current_desk_id, target_desk_id):
    target_desk = Desk.query.get(target_desk_id)
    if target_desk.is_occupied:
        return False, f"Bàn {target_desk.name} đang có khách, không thể chuyển đến!"

    receipt = Receipt.query.filter_by(desk_id=current_desk_id, payment_status=False).first()
    if not receipt:
        return False, "Bàn hiện tại chưa có đơn hàng nào!"

    receipt.desk_id = target_desk_id

    current_desk = Desk.query.get(current_desk_id)
    current_desk.is_occupied = False
    target_desk.is_occupied = True

    db.session.commit()
    return True, "Chuyển bàn thành công!"


def merge_desks(source_desk_id, target_desk_id):
    if source_desk_id == target_desk_id:
        return False, "Không thể gộp vào chính nó!"

    source_receipt = Receipt.query.filter_by(desk_id=source_desk_id, payment_status=False).first()
    target_receipt = Receipt.query.filter_by(desk_id=target_desk_id, payment_status=False).first()

    if not source_receipt:
        return False, "Bàn nguồn không có đơn để gộp!"

    if not target_receipt:
        return switch_desk(source_desk_id, target_desk_id)

    for source_item in source_receipt.details:
        target_item = ReceiptDetail.query.filter_by(
            receipt_id=target_receipt.id,
            product_id=source_item.product_id,
            kitchen_status=source_item.kitchen_status
        ).first()

        if target_item:
            target_item.quantity += source_item.quantity
            db.session.delete(source_item)
        else:
            source_item.receipt_id = target_receipt.id

    db.session.delete(source_receipt)

    source_desk = Desk.query.get(source_desk_id)
    source_desk.is_occupied = False
    target_desk = Desk.query.get(target_desk_id)

    db.session.commit()
    return True, f"Đã gộp đơn từ {source_desk.name} sang bàn {target_desk.name}!"