# models.py

from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from flask_login import UserMixin
import json, hashlib, os
from __init__ import db, app
import enum



class UserRole(enum.Enum):
    """
    Phân quyền người dùng (Authorization).
    Quyết định ai được truy cập vào trang nào (Bếp, Thu ngân, hay Admin).
    """
    ADMIN = 1
    USER = 2
    KITCHEN = 3
    CASHIER = 4


class KitchenStatus(enum.Enum):
    WAITING = "Chờ gửi"
    PENDING = "Chờ nấu"
    COOKING = "Đang nấu"
    DONE = "Hoàn tất"


class PaymentMethod(enum.Enum):

    CASH = "Tiền mặt"
    CARD = "Thẻ ngân hàng"
    TRANSFER = "Chuyển khoản"

class Base(db.Model):
    __abstract__ = True
    id = Column(Integer, primary_key=True, autoincrement=True)
    active = Column(Boolean, default=True)
    created_date = Column(DateTime, default=datetime.now())


class User(Base, UserMixin):
    __tablename__ = 'user'
    __table_args__ = {'extend_existing': True}

    name = Column(String(50), nullable=False)
    username = Column(String(50), nullable=False, unique=True)
    password = Column(String(100), nullable=False)
    avatar = Column(String(300), default="https://placehold.co/150")
    user_role = Column(Enum(UserRole), default=UserRole.USER)

    def __str__(self): return self.name


class Category(Base):

    __tablename__ = 'category'
    name = Column(String(50), nullable=False)
    products = relationship('Product', backref='category', lazy=True)

    def __str__(self): return self.name


class Product(Base):
    __tablename__ = 'product'
    id = Column(Integer, primary_key=True, autoincrement=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, default="Món ngon nhà làm")
    price = Column(Float, default=0)
    image = Column(String(200))

    category_id = Column(Integer, ForeignKey('category.id'), nullable=False)

    def __str__(self): return self.name


class Desk(Base):

    __tablename__ = 'desk'
    name = Column(String(50), nullable=False)
    is_occupied = Column(Boolean, default=False)


class Receipt(Base):

    __tablename__ = 'receipt'
    __table_args__ = {'extend_existing': True}

    created_date = Column(DateTime, default=datetime.now())
    updated_date = Column(DateTime, onupdate=datetime.now())

    total_price = Column(Float, default=0)
    payment_status = Column(Boolean, default=False)
    request_payment = Column(Boolean, default=False)
    payment_method = Column(Enum(PaymentMethod), nullable=True)
    discount = Column(Float, default=0)
    vat = Column(Float, default=0)

    user_id = Column(Integer, ForeignKey('user.id'))
    desk_id = Column(Integer, ForeignKey('desk.id'))

    desk = relationship('Desk', backref='receipts')

    details = relationship('ReceiptDetail', backref='receipt', lazy=True)


class ReceiptDetail(Base):
    __tablename__ = 'receipt_detail'
    __table_args__ = {'extend_existing': True}

    receipt_id = Column(Integer, ForeignKey('receipt.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('product.id'), nullable=False)

    quantity = Column(Integer, default=1)
    unit_price = Column(Float, default=0)


    kitchen_status = Column(Enum(KitchenStatus), default=KitchenStatus.PENDING)
    note = Column(String(255), nullable=True, default="")

    product = relationship('Product')



if __name__ == '__main__':
    with app.app_context():

        db.drop_all()
        db.create_all()

        try:
            with open("D:/CNPM/RestaurantApp/data/categories.json", encoding="utf-8") as f:
                categories = json.load(f)
                for c in categories:
                    db.session.add(Category(id=c['id'], name=c['name']))
        except Exception as e:
            print(f"Lỗi Category: {e}")

        try:
            with open("D:/CNPM/RestaurantApp/data/products.json", encoding="utf-8") as f:
                products = json.load(f)
                for p in products:
                    db.session.add(Product(
                        id=p['id'], name=p['name'], price=p['price'],
                        image=p.get('image'), category_id=p.get('category_id')
                    ))
        except Exception as e:
            print(f"Lỗi Product: {e}")

        try:
            with open("D:/CNPM/RestaurantApp/data/tables.json", encoding="utf-8") as f:
                tables = json.load(f)
                for t in tables:
                    is_occ = str(t.get('is_occupied')).lower() == 'true'
                    db.session.add(Desk(id=t['id'], name=t['name'], is_occupied=is_occ))
        except Exception as e:
            print(f"Lỗi Tables: {e}")


        def get_pass(raw):
            return hashlib.md5(raw.encode('utf-8')).hexdigest()


        u1 = User(name='Quản trị viên', username='admin', password=get_pass('123456'), user_role=UserRole.ADMIN)
        u2 = User(name='Nhân viên Order', username='order', password=get_pass('123456'), user_role=UserRole.USER)
        u3 = User(name='Đầu bếp trưởng', username='kitchen', password=get_pass('123456'), user_role=UserRole.KITCHEN)
        u4 = User(name='Thu ngân', username='cashier', password=get_pass('123456'), user_role=UserRole.CASHIER)
        db.session.add_all([u1, u2, u3, u4])

        db.session.commit()
        print(">>> ĐÃ KHỞI TẠO LẠI CSDL & CẤU HÌNH HỆ THỐNG THÀNH CÔNG!")