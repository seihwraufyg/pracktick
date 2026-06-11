import json
import xml.etree.ElementTree as ET
from xml.dom import minidom
from typing import Dict
from datetime import datetime
from logger_config import app_logger
from models import Order, OrderItem, Customer

class DataExportImport:
    def __init__(self, database):
        self.db = database
        app_logger.info("Модуль экспорта/импорта инициализирован")
    
    def export_to_json(self, filename: str) -> bool:
        try:
            customers = self.db.get_all_customers()
            orders = self.db.get_all_orders()
            
            export_data = {
                "export_date": datetime.now().isoformat(),
                "customers": [c.to_dict() for c in customers],
                "orders": []
            }
            
            for order in orders:
                order_dict = order.to_dict(include_items=True)
                if 'customer_name' in order_dict:
                    del order_dict['customer_name']
                export_data["orders"].append(order_dict)
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            app_logger.info(f"Экспортировано {len(export_data['orders'])} заказов в {filename}")
            print(f" Экспорт завершён! Сохранено {len(export_data['orders'])} заказов")
            return True
            
        except Exception as e:
            app_logger.error(f"Ошибка экспорта: {e}")
            print(f" Ошибка: {e}")
            return False
    
    def import_from_json(self, filename: str) -> Dict:
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            stats = {"customers_imported": 0, "orders_imported": 0, "errors": []}
            customer_id_map = {}
            
            for customer_data in data.get('customers', []):
                try:
                    existing = None
                    for c in self.db.get_all_customers():
                        if c.name == customer_data['name'] and c.phone == customer_data.get('phone'):
                            existing = c
                            break
                    
                    if existing:
                        customer_id_map[customer_data['id']] = existing.id
                    else:
                        customer = Customer.from_dict(customer_data)
                        customer.id = None
                        new_id = self.db.create_customer(customer)
                        customer_id_map[customer_data['id']] = new_id
                        stats["customers_imported"] += 1
                except Exception as e:
                    stats["errors"].append(f"Клиент: {e}")
            
            for order_data in data.get('orders', []):
                try:
                    new_customer_id = customer_id_map.get(order_data['customer_id'])
                    if not new_customer_id:
                        stats["errors"].append(f"Заказ {order_data.get('id')}: клиент не найден")
                        continue
                    
                    order_data['customer_id'] = new_customer_id
                    order = Order.from_dict(order_data)
                    order.id = None
                    
                    self.db.create_order(order)
                    stats["orders_imported"] += 1
                except Exception as e:
                    stats["errors"].append(f"Заказ: {e}")
            
            print(f"\n Импорт завершён! Добавлено клиентов: {stats['customers_imported']}, заказов: {stats['orders_imported']}")
            return stats
            
        except FileNotFoundError:
            print(f" Файл {filename} не найден")
            return {"error": "file_not_found"}
        except Exception as e:
            print(f" Ошибка: {e}")
            return {"error": str(e)}
    
    def export_to_xml(self, filename: str) -> bool:
        try:
            root = ET.Element("delivery_system")
            root.set("export_date", datetime.now().isoformat())
            
            customers = self.db.get_all_customers()
            orders = self.db.get_all_orders()
            
            customers_elem = ET.SubElement(root, "customers")
            for customer in customers:
                customer_elem = ET.SubElement(customers_elem, "customer")
                ET.SubElement(customer_elem, "id").text = str(customer.id)
                ET.SubElement(customer_elem, "name").text = customer.name
                ET.SubElement(customer_elem, "phone").text = customer.phone or ""
                ET.SubElement(customer_elem, "address").text = customer.address or ""
            
            orders_elem = ET.SubElement(root, "orders")
            for order in orders:
                order_elem = ET.SubElement(orders_elem, "order")
                ET.SubElement(order_elem, "id").text = str(order.id)
                ET.SubElement(order_elem, "customer_id").text = str(order.customer_id)
                ET.SubElement(order_elem, "order_date").text = order.order_date
                ET.SubElement(order_elem, "status").text = order.status
                ET.SubElement(order_elem, "total").text = str(order.total)
                
                items_elem = ET.SubElement(order_elem, "items")
                for item in order.items:
                    item_elem = ET.SubElement(items_elem, "item")
                    ET.SubElement(item_elem, "product_name").text = item.product_name
                    ET.SubElement(item_elem, "quantity").text = str(item.quantity)
                    ET.SubElement(item_elem, "price").text = str(item.price)
            
            xml_str = ET.tostring(root, encoding='unicode')
            dom = minidom.parseString(xml_str)
            pretty_xml = dom.toprettyxml(indent="  ")
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(pretty_xml)
            
            print(f" Экспорт в XML завершён! Сохранено {len(orders)} заказов")
            return True
            
        except Exception as e:
            print(f" Ошибка: {e}")
            return False
    
    def import_from_xml(self, filename: str) -> Dict:
        try:
            tree = ET.parse(filename)
            root = tree.getroot()
            
            stats = {"customers_imported": 0, "orders_imported": 0, "errors": []}
            customer_id_map = {}
            
            customers_elem = root.find("customers")
            if customers_elem:
                for customer_elem in customers_elem.findall("customer"):
                    try:
                        name = customer_elem.find("name").text
                        phone = customer_elem.find("phone").text or ""
                        address = customer_elem.find("address").text or ""
                        old_id = int(customer_elem.find("id").text)
                        
                        existing = None
                        for c in self.db.get_all_customers():
                            if c.name == name and c.phone == phone:
                                existing = c
                                break
                        
                        if existing:
                            customer_id_map[old_id] = existing.id
                        else:
                            customer = Customer(id=None, name=name, phone=phone, address=address)
                            new_id = self.db.create_customer(customer)
                            customer_id_map[old_id] = new_id
                            stats["customers_imported"] += 1
                    except Exception as e:
                        stats["errors"].append(f"Клиент: {e}")
            
            orders_elem = root.find("orders")
            if orders_elem:
                for order_elem in orders_elem.findall("order"):
                    try:
                        old_customer_id = int(order_elem.find("customer_id").text)
                        new_customer_id = customer_id_map.get(old_customer_id)
                        
                        if not new_customer_id:
                            continue
                        
                        items = []
                        items_elem = order_elem.find("items")
                        if items_elem:
                            for item_elem in items_elem.findall("item"):
                                item = OrderItem(
                                    product_name=item_elem.find("product_name").text,
                                    quantity=int(item_elem.find("quantity").text),
                                    price=float(item_elem.find("price").text)
                                )
                                items.append(item)
                        
                        order = Order(
                            id=None,
                            customer_id=new_customer_id,
                            order_date=order_elem.find("order_date").text,
                            status=order_elem.find("status").text,
                            items=items
                        )
                        
                        self.db.create_order(order)
                        stats["orders_imported"] += 1
                    except Exception as e:
                        stats["errors"].append(f"Заказ: {e}")
            
            print(f"\n Импорт из XML завершён! Клиентов: {stats['customers_imported']}, заказов: {stats['orders_imported']}")
            return stats
            
        except Exception as e:
            print(f" Ошибка: {e}")
            return {"error": str(e)}