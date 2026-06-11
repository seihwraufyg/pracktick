import sqlite3
from typing import List, Optional, Dict
from datetime import datetime, timedelta
from logger_config import app_logger
from models import Customer, Order, OrderItem, ORDER_STATUSES

class Database:
    def __init__(self, db_path='data/delivery.db'):
        self.db_path = db_path
        self.init_database()
        app_logger.info(f"База данных инициализирована: {db_path}")
    
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS customers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    phone TEXT,
                    address TEXT
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_id INTEGER NOT NULL,
                    order_date TEXT NOT NULL,
                    status TEXT CHECK(status IN ('новый', 'в доставке', 'выполнен', 'отменён')),
                    total REAL NOT NULL,
                    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS order_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id INTEGER NOT NULL,
                    product_name TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
                )
            ''')
            conn.commit()
    
    def create_customer(self, customer: Customer) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('INSERT INTO customers (name, phone, address) VALUES (?, ?, ?)',
                          (customer.name, customer.phone, customer.address))
            conn.commit()
            app_logger.info(f"Создан клиент: {customer.name}")
            return cursor.lastrowid
    
    def get_customer(self, customer_id: int) -> Optional[Customer]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM customers WHERE id = ?', (customer_id,))
            row = cursor.fetchone()
            if row:
                return Customer(id=row['id'], name=row['name'], phone=row['phone'], address=row['address'])
            return None
    
    def get_all_customers(self) -> List[Customer]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM customers ORDER BY name')
            return [Customer(id=row['id'], name=row['name'], phone=row['phone'], address=row['address']) 
                    for row in cursor.fetchall()]
    
    def update_customer(self, customer: Customer) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE customers SET name = ?, phone = ?, address = ? WHERE id = ?',
                          (customer.name, customer.phone, customer.address, customer.id))
            conn.commit()
            return cursor.rowcount > 0
    
    def delete_customer(self, customer_id: int) -> bool:
        # Сначала проверяем, есть ли у клиента заказы
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM orders WHERE customer_id = ?', (customer_id,))
            orders_count = cursor.fetchone()[0]
            
            if orders_count > 0:
                raise ValueError(f"Нельзя удалить клиента с ID {customer_id} - у него есть {orders_count} заказ(ов)")
            
            cursor.execute('DELETE FROM customers WHERE id = ?', (customer_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def create_order(self, order: Order) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('INSERT INTO orders (customer_id, order_date, status, total) VALUES (?, ?, ?, ?)',
                          (order.customer_id, order.order_date, order.status, order.total))
            order_id = cursor.lastrowid
            for item in order.items:
                cursor.execute('INSERT INTO order_items (order_id, product_name, quantity, price) VALUES (?, ?, ?, ?)',
                              (order_id, item.product_name, item.quantity, item.price))
            conn.commit()
            app_logger.info(f"Создан заказ #{order_id} на сумму {order.total} руб.")
            return order_id
    
    def get_order(self, order_id: int) -> Optional[Order]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT o.*, c.name as customer_name FROM orders o
                JOIN customers c ON o.customer_id = c.id WHERE o.id = ?
            ''', (order_id,))
            order_row = cursor.fetchone()
            if not order_row:
                return None
            cursor.execute('SELECT * FROM order_items WHERE order_id = ?', (order_id,))
            items = [OrderItem(product_name=row['product_name'], quantity=row['quantity'], price=row['price'])
                    for row in cursor.fetchall()]
            order = Order(id=order_row['id'], customer_id=order_row['customer_id'],
                         order_date=order_row['order_date'], status=order_row['status'], items=items)
            order.customer_name = order_row['customer_name']
            return order
    
    def get_all_orders(self, status: str = None) -> List[Order]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if status:
                cursor.execute('''
                    SELECT o.*, c.name as customer_name FROM orders o
                    JOIN customers c ON o.customer_id = c.id WHERE o.status = ? ORDER BY o.order_date DESC
                ''', (status,))
            else:
                cursor.execute('''
                    SELECT o.*, c.name as customer_name FROM orders o
                    JOIN customers c ON o.customer_id = c.id ORDER BY o.order_date DESC
                ''')
            orders = []
            for row in cursor.fetchall():
                cursor.execute('SELECT * FROM order_items WHERE order_id = ?', (row['id'],))
                items = [OrderItem(product_name=item['product_name'], quantity=item['quantity'], price=item['price'])
                        for item in cursor.fetchall()]
                order = Order(id=row['id'], customer_id=row['customer_id'],
                             order_date=row['order_date'], status=row['status'], items=items)
                order.customer_name = row['customer_name']
                orders.append(order)
            return orders
    
    def update_order(self, order: Order) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE orders SET customer_id = ?, order_date = ?, status = ?, total = ? WHERE id = ?',
                          (order.customer_id, order.order_date, order.status, order.total, order.id))
            cursor.execute('DELETE FROM order_items WHERE order_id = ?', (order.id,))
            for item in order.items:
                cursor.execute('INSERT INTO order_items (order_id, product_name, quantity, price) VALUES (?, ?, ?, ?)',
                              (order.id, item.product_name, item.quantity, item.price))
            conn.commit()
            return cursor.rowcount > 0
    
    def delete_order(self, order_id: int) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM orders WHERE id = ?', (order_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def get_orders_count_by_status(self) -> Dict[str, int]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            result = {}
            for status in ORDER_STATUSES:
                cursor.execute('SELECT COUNT(*) FROM orders WHERE status = ?', (status,))
                result[status] = cursor.fetchone()[0]
            return result
    
    def get_top_customers(self, limit: int = 3) -> List[Dict]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT c.id, c.name, c.phone, COUNT(o.id) as orders_count, SUM(o.total) as total_spent
                FROM customers c JOIN orders o ON c.id = o.customer_id
                WHERE o.status != 'отменён' GROUP BY c.id ORDER BY total_spent DESC LIMIT ?
            ''', (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_revenue_by_period(self, period: str) -> float:
        today = datetime.now().date()
        if period == 'day':
            start_date = today
        elif period == 'week':
            start_date = today - timedelta(days=7)
        else:
            start_date = today - timedelta(days=30)
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT SUM(total) FROM orders WHERE status != "отменён" AND date(order_date) >= ?',
                          (start_date.isoformat(),))
            return cursor.fetchone()[0] or 0.0