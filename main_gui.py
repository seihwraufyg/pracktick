import tkinter as tk
from tkinter import ttk, messagebox, Toplevel
from datetime import datetime
from database import Database
from models import Customer, Order, OrderItem, ORDER_STATUSES
from data_export import DataExportImport

class DeliveryGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Система управления доставкой")
        self.root.geometry("1100x600")
        
        self.db = Database()
        self.exporter = DataExportImport(self.db)
        
        self._create_widgets()
        self._refresh_orders_list()
    
    def _create_widgets(self):
        # Верхняя панель
        top_frame = ttk.Frame(self.root)
        top_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(top_frame, text=" Добавить заказ", command=self._add_order).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text=" Редактировать", command=self._edit_order).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text=" Удалить", command=self._delete_order).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text=" Клиенты", command=self._manage_customers).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text=" Отчёт", command=self._show_report).pack(side=tk.LEFT, padx=5)
        
        # Фильтр
        ttk.Label(top_frame, text="Фильтр:").pack(side=tk.LEFT, padx=(20,5))
        self.status_filter = ttk.Combobox(top_frame, values=['все'] + ORDER_STATUSES, width=15)
        self.status_filter.set('все')
        self.status_filter.pack(side=tk.LEFT, padx=5)
        self.status_filter.bind('<<ComboboxSelected>>', lambda e: self._refresh_orders_list())
        
        ttk.Button(top_frame, text=" Обновить", command=self._refresh_orders_list).pack(side=tk.LEFT, padx=5)
        
        # Экспорт
        ttk.Label(top_frame, text="Экспорт:").pack(side=tk.LEFT, padx=(20,5))
        self.export_format = ttk.Combobox(top_frame, values=['JSON', 'XML'], width=8)
        self.export_format.set('JSON')
        self.export_format.pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text=" Экспорт", command=self._export_data).pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text=" Импорт", command=self._import_data).pack(side=tk.LEFT, padx=5)
        
        # Таблица заказов
        columns = ('ID', 'Дата', 'Клиент', 'Статус', 'Сумма', 'Товары')
        self.tree = ttk.Treeview(self.root, columns=columns, show='headings', height=20)
        
        for col in columns:
            self.tree.heading(col, text=col)
        
        self.tree.column('ID', width=50)
        self.tree.column('Дата', width=100)
        self.tree.column('Клиент', width=200)
        self.tree.column('Статус', width=100)
        self.tree.column('Сумма', width=100)
        self.tree.column('Товары', width=400)
        
        scrollbar = ttk.Scrollbar(self.root, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(10,0), pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, padx=(0,10), pady=10)
        
        self.tree.bind('<Double-Button-1>', lambda e: self._edit_order())
    
    def _refresh_orders_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        status = self.status_filter.get()
        if status == 'все':
            orders = self.db.get_all_orders()
        else:
            orders = self.db.get_all_orders(status=status)
        
        for order in orders:
            items_str = ", ".join([f"{i.product_name}({i.quantity})" for i in order.items[:3]])
            if len(order.items) > 3:
                items_str += "..."
            
            self.tree.insert('', tk.END, values=(
                order.id, order.order_date, order.customer_name,
                order.status, f"{order.total:.2f}", items_str
            ))
    
    def _add_order(self):
        dialog = OrderDialog(self.root, self.db)
        self.root.wait_window(dialog.dialog)
        self._refresh_orders_list()
    
    def _edit_order(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите заказ")
            return
        order_id = self.tree.item(selected[0])['values'][0]
        order = self.db.get_order(order_id)
        if order:
            dialog = OrderDialog(self.root, self.db, order)
            self.root.wait_window(dialog.dialog)
            self._refresh_orders_list()
    
    def _delete_order(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите заказ")
            return
        if messagebox.askyesno("Подтверждение", "Удалить заказ?"):
            order_id = self.tree.item(selected[0])['values'][0]
            self.db.delete_order(order_id)
            self._refresh_orders_list()
    
    def _manage_customers(self):
        CustomerDialog(self.root, self.db)
        self._refresh_orders_list()
    
    def _show_report(self):
        ReportWindow(self.root, self.db)
    
    def _export_data(self):
        filename = f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        if self.export_format.get() == 'JSON':
            self.exporter.export_to_json(filename + '.json')
        else:
            self.exporter.export_to_xml(filename + '.xml')
        messagebox.showinfo("Экспорт", f"Экспортировано в {filename}")
    
    def _import_data(self):
        from tkinter import filedialog
        filename = filedialog.askopenfilename(filetypes=[("JSON/XML", "*.json *.xml")])
        if filename:
            if filename.endswith('.json'):
                self.exporter.import_from_json(filename)
            else:
                self.exporter.import_from_xml(filename)
            self._refresh_orders_list()

class OrderDialog:
    def __init__(self, parent, db, order=None):
        self.db = db
        self.order = order
        self.items = []
        
        self.dialog = Toplevel(parent)
        self.dialog.title("Редактирование заказа" if order else "Новый заказ")
        self.dialog.geometry("600x500")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self._create_widgets()
        if order:
            self._load_order_data()
    
    def _create_widgets(self):
        row = 0
        
        ttk.Label(self.dialog, text="Клиент:").grid(row=row, column=0, padx=10, pady=5, sticky=tk.W)
        self.customer_combo = ttk.Combobox(self.dialog, width=40)
        self.customer_combo.grid(row=row, column=1, padx=10, pady=5)
        self._refresh_customers()
        row += 1
        
        ttk.Label(self.dialog, text="Статус:").grid(row=row, column=0, padx=10, pady=5, sticky=tk.W)
        self.status_combo = ttk.Combobox(self.dialog, values=ORDER_STATUSES, width=20)
        self.status_combo.grid(row=row, column=1, padx=10, pady=5, sticky=tk.W)
        self.status_combo.set('новый')
        row += 1
        
        ttk.Label(self.dialog, text="Товары:").grid(row=row, column=0, padx=10, pady=5, sticky=tk.NW)
        
        columns = ('Товар', 'Кол-во', 'Цена', 'Сумма')
        self.items_tree = ttk.Treeview(self.dialog, columns=columns, show='headings', height=6)
        for col in columns:
            self.items_tree.heading(col, text=col)
        self.items_tree.column('Товар', width=200)
        self.items_tree.column('Кол-во', width=80)
        self.items_tree.column('Цена', width=100)
        self.items_tree.column('Сумма', width=100)
        self.items_tree.grid(row=row, column=1, padx=10, pady=5)
        
        btn_frame = ttk.Frame(self.dialog)
        btn_frame.grid(row=row+1, column=1, padx=10, pady=5)
        ttk.Button(btn_frame, text=" Добавить", command=self._add_item).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text=" Удалить", command=self._remove_item).pack(side=tk.LEFT, padx=5)
        
        row += 3
        ttk.Label(self.dialog, text="Итого:").grid(row=row, column=0, padx=10, pady=10, sticky=tk.W)
        self.total_label = ttk.Label(self.dialog, text="0.00 руб.", font=('Arial', 12, 'bold'))
        self.total_label.grid(row=row, column=1, padx=10, pady=10, sticky=tk.W)
        
        btn_frame2 = ttk.Frame(self.dialog)
        btn_frame2.grid(row=row+1, column=0, columnspan=2, pady=20)
        ttk.Button(btn_frame2, text="Сохранить", command=self._save).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame2, text="Отмена", command=self.dialog.destroy).pack(side=tk.LEFT, padx=10)
    
    def _refresh_customers(self):
        customers = self.db.get_all_customers()
        self.customer_combo['values'] = [f"{c.id} - {c.name}" for c in customers]
    
    def _add_item(self):
        dialog = Toplevel(self.dialog)
        dialog.title("Добавить товар")
        dialog.geometry("400x250")
        
        ttk.Label(dialog, text="Название:").pack(pady=5)
        name_entry = ttk.Entry(dialog, width=40)
        name_entry.pack(pady=5)
        
        ttk.Label(dialog, text="Количество:").pack(pady=5)
        qty_entry = ttk.Entry(dialog, width=20)
        qty_entry.pack(pady=5)
        
        ttk.Label(dialog, text="Цена:").pack(pady=5)
        price_entry = ttk.Entry(dialog, width=20)
        price_entry.pack(pady=5)
        
        def save():
            try:
                name = name_entry.get()
                qty = int(qty_entry.get())
                price = float(price_entry.get())
                if name and qty > 0 and price > 0:
                    self.items.append(OrderItem(name, qty, price))
                    self._update_items_list()
                    dialog.destroy()
            except ValueError:
                messagebox.showerror("Ошибка", "Введите числа")
        
        ttk.Button(dialog, text="Добавить", command=save).pack(pady=20)
    
    def _remove_item(self):
        selected = self.items_tree.selection()
        if selected:
            idx = self.items_tree.index(selected[0])
            self.items.pop(idx)
            self._update_items_list()
    
    def _update_items_list(self):
        for item in self.items_tree.get_children():
            self.items_tree.delete(item)
        
        total = 0
        for item in self.items:
            item_total = item.quantity * item.price
            total += item_total
            self.items_tree.insert('', tk.END, values=(
                item.product_name, item.quantity, f"{item.price:.2f}", f"{item_total:.2f}"
            ))
        self.total_label.config(text=f"{total:.2f} руб.")
    
    def _load_order_data(self):
        for i, val in enumerate(self.customer_combo['values']):
            if val.startswith(str(self.order.customer_id)):
                self.customer_combo.current(i)
                break
        self.status_combo.set(self.order.status)
        self.items = self.order.items.copy()
        self._update_items_list()
    
    def _save(self):
        customer_str = self.customer_combo.get()
        if not customer_str:
            messagebox.showerror("Ошибка", "Выберите клиента")
            return
        if not self.items:
            messagebox.showerror("Ошибка", "Добавьте товары")
            return
        
        customer_id = int(customer_str.split(' - ')[0])
        
        if self.order:
            self.order.customer_id = customer_id
            self.order.status = self.status_combo.get()
            self.order.items = self.items
            self.db.update_order(self.order)
        else:
            order = Order(id=None, customer_id=customer_id, order_date=datetime.now().date().isoformat(),
                         status=self.status_combo.get(), items=self.items)
            self.db.create_order(order)
        
        self.dialog.destroy()
        messagebox.showinfo("Успех", "Заказ сохранён")

class CustomerDialog:
    def __init__(self, parent, db):
        self.db = db
        self.dialog = Toplevel(parent)
        self.dialog.title("Клиенты")
        self.dialog.geometry("700x400")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self._create_widgets()
        self._refresh_list()
    
    def _create_widgets(self):
        btn_frame = ttk.Frame(self.dialog)
        btn_frame.pack(fill=tk.X, padx=10, pady=5)
        ttk.Button(btn_frame, text="➕ Добавить", command=self._add).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="✏️ Редактировать", command=self._edit).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🗑️ Удалить", command=self._delete).pack(side=tk.LEFT, padx=5)
        
        columns = ('ID', 'Имя', 'Телефон', 'Адрес')
        self.tree = ttk.Treeview(self.dialog, columns=columns, show='headings', height=15)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    def _refresh_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for c in self.db.get_all_customers():
            self.tree.insert('', tk.END, values=(c.id, c.name, c.phone, c.address))
    
    def _add(self):
        dialog = CustomerEditDialog(self.dialog, self.db)
        self.dialog.wait_window(dialog.dialog)
        self._refresh_list()
    
    def _edit(self):
        selected = self.tree.selection()
        if selected:
            customer_id = self.tree.item(selected[0])['values'][0]
            customer = self.db.get_customer(customer_id)
            if customer:
                dialog = CustomerEditDialog(self.dialog, self.db, customer)
                self.dialog.wait_window(dialog.dialog)
                self._refresh_list()
    
    def _delete(self):
        selected = self.tree.selection()
        if selected:
            customer_id = self.tree.item(selected[0])['values'][0]
            if messagebox.askyesno("Подтверждение", "Удалить клиента?"):
                try:
                    self.db.delete_customer(customer_id)
                    self._refresh_list()
                except ValueError as e:
                    messagebox.showerror("Ошибка", str(e))

class CustomerEditDialog:
    def __init__(self, parent, db, customer=None):
        self.db = db
        self.customer = customer
        self.dialog = Toplevel(parent)
        self.dialog.title("Клиент")
        self.dialog.geometry("400x300")
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self._create_widgets()
        if customer:
            self._load_data()
    
    def _create_widgets(self):
        row = 0
        ttk.Label(self.dialog, text="Имя:").grid(row=row, column=0, padx=10, pady=5, sticky=tk.W)
        self.name_entry = ttk.Entry(self.dialog, width=40)
        self.name_entry.grid(row=row, column=1, padx=10, pady=5)
        row += 1
        
        ttk.Label(self.dialog, text="Телефон:").grid(row=row, column=0, padx=10, pady=5, sticky=tk.W)
        self.phone_entry = ttk.Entry(self.dialog, width=40)
        self.phone_entry.grid(row=row, column=1, padx=10, pady=5)
        row += 1
        
        ttk.Label(self.dialog, text="Адрес:").grid(row=row, column=0, padx=10, pady=5, sticky=tk.W)
        self.address_entry = ttk.Entry(self.dialog, width=40)
        self.address_entry.grid(row=row, column=1, padx=10, pady=5)
        row += 1
        
        btn_frame = ttk.Frame(self.dialog)
        btn_frame.grid(row=row, column=0, columnspan=2, pady=20)
        ttk.Button(btn_frame, text="Сохранить", command=self._save).pack(side=tk.LEFT, padx=10)
        ttk.Button(btn_frame, text="Отмена", command=self.dialog.destroy).pack(side=tk.LEFT, padx=10)
    
    def _load_data(self):
        self.name_entry.insert(0, self.customer.name)
        self.phone_entry.insert(0, self.customer.phone)
        self.address_entry.insert(0, self.customer.address)
    
    def _save(self):
        name = self.name_entry.get()
        if not name:
            messagebox.showerror("Ошибка", "Введите имя")
            return
        if self.customer:
            self.customer.name = name
            self.customer.phone = self.phone_entry.get()
            self.customer.address = self.address_entry.get()
            self.db.update_customer(self.customer)
        else:
            customer = Customer(id=None, name=name, phone=self.phone_entry.get(), address=self.address_entry.get())
            self.db.create_customer(customer)
        self.dialog.destroy()
        messagebox.showinfo("Успех", "Сохранено")

class ReportWindow:
    def __init__(self, parent, db):
        self.db = db
        self.window = Toplevel(parent)
        self.window.title("Отчёт")
        self.window.geometry("600x500")
        
        period_frame = ttk.Frame(self.window)
        period_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(period_frame, text="Период:").pack(side=tk.LEFT, padx=5)
        self.period_var = tk.StringVar(value="month")
        ttk.Radiobutton(period_frame, text="День", variable=self.period_var, value="day", command=self._refresh).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(period_frame, text="Неделя", variable=self.period_var, value="week", command=self._refresh).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(period_frame, text="Месяц", variable=self.period_var, value="month", command=self._refresh).pack(side=tk.LEFT, padx=5)
        
        self.text_area = tk.Text(self.window, wrap=tk.WORD, font=('Courier', 10))
        scrollbar = ttk.Scrollbar(self.window, orient=tk.VERTICAL, command=self.text_area.yview)
        self.text_area.configure(yscrollcommand=scrollbar.set)
        self.text_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=10)
        
        self._refresh()
    
    def _refresh(self):
        self.text_area.delete(1.0, tk.END)
        period = self.period_var.get()
        period_names = {'day': 'день', 'week': 'неделю', 'month': 'месяц'}
        
        report = f"\n{'='*60}\n ОТЧЁТ ЗА {period_names[period].upper()}\n{'='*60}\n\n"
        
        report += " Статусы заказов:\n"
        for status, count in self.db.get_orders_count_by_status().items():
            report += f"   {status}: {count} шт.\n"
        
        report += "\n Топ-3 клиента:\n"
        for i, c in enumerate(self.db.get_top_customers(3), 1):
            report += f"   {i}. {c['name']} - {c['total_spent']:.2f} руб.\n"
        
        report += f"\n Выручка за {period_names[period]}: {self.db.get_revenue_by_period(period):.2f} руб.\n"
        report += f"\n{'='*60}\n"
        
        self.text_area.insert(1.0, report)

def main():
    root = tk.Tk()
    app = DeliveryGUI(root)
    root.mainloop()

if __name__ == '__main__':
    main()