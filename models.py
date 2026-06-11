from dataclasses import dataclass
from typing import List, Optional

@dataclass
class Customer:
    id: Optional[int]
    name: str
    phone: str
    address: str
    
    def to_dict(self):
        return {'id': self.id, 'name': self.name, 'phone': self.phone, 'address': self.address}
    
    @classmethod
    def from_dict(cls, data):
        return cls(id=data.get('id'), name=data['name'], phone=data.get('phone', ''), address=data.get('address', ''))


@dataclass
class OrderItem:
    product_name: str
    quantity: int
    price: float
    
    @property
    def total(self):
        return self.quantity * self.price
    
    def to_dict(self):
        return {'product_name': self.product_name, 'quantity': self.quantity, 'price': self.price}
    
    @classmethod
    def from_dict(cls, data):
        return cls(product_name=data['product_name'], quantity=data['quantity'], price=data['price'])


@dataclass
class Order:
    id: Optional[int]
    customer_id: int
    order_date: str
    status: str
    items: List[OrderItem]
    
    def __post_init__(self):
        self._total = None
    
    @property
    def total(self):
        if self._total is None:
            self._total = sum(item.total for item in self.items)
        return self._total
    
    def to_dict(self, include_items=True):
        result = {
            'id': self.id, 'customer_id': self.customer_id,
            'order_date': self.order_date, 'status': self.status, 'total': self.total
        }
        if include_items:
            result['items'] = [item.to_dict() for item in self.items]
        return result
    
    @classmethod
    def from_dict(cls, data):
        items = [OrderItem.from_dict(item) for item in data.get('items', [])]
        return cls(id=data.get('id'), customer_id=data['customer_id'],
                   order_date=data['order_date'], status=data['status'].lower(), items=items)


ORDER_STATUSES = ['новый', 'в доставке', 'выполнен', 'отменён']