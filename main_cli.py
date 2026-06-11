#!/usr/bin/env python3
import argparse
import sys
from datetime import datetime
from logger_config import app_logger
from database import Database
from models import Customer, Order, OrderItem, ORDER_STATUSES
from data_export import DataExportImport

class DeliveryCLI:
    def __init__(self):
        self.db = Database()
        self.exporter = DataExportImport(self.db)
        app_logger.info("CLI приложение запущено")
    
    def run(self):
        parser = self._create_parser()
        args = parser.parse_args()
        
        if hasattr(args, 'func'):
            try:
                args.func(args)
            except Exception as e:
                print(f" Ошибка: {e}")
                sys.exit(1)
        else:
            parser.print_help()
    
    def _create_parser(self):
        parser = argparse.ArgumentParser(
            description='Система управления доставкой',
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog='''
Примеры:
  python main_cli.py report --period month
  python main_cli.py export --file orders.json
  python main_cli.py import --file orders.xml
            '''
        )
        
        subparsers = parser.add_subparsers(dest='command')
        
        # report
        report_parser = subparsers.add_parser('report', help='Показать отчёт')
        report_parser.add_argument('--period', choices=['day', 'week', 'month'], default='month')
        report_parser.set_defaults(func=self._cmd_report)
        
        # export
        export_parser = subparsers.add_parser('export', help='Экспорт заказов')
        export_parser.add_argument('--file', required=True, help='.json или .xml')
        export_parser.set_defaults(func=self._cmd_export)
        
        # import
        import_parser = subparsers.add_parser('import', help='Импорт заказов')
        import_parser.add_argument('--file', required=True, help='.json или .xml')
        import_parser.set_defaults(func=self._cmd_import)
        
        # customer
        customer_parser = subparsers.add_parser('customer', help='Управление клиентами')
        customer_subparsers = customer_parser.add_subparsers(dest='action')
        
        list_parser = customer_subparsers.add_parser('list', help='Список клиентов')
        list_parser.set_defaults(func=self._cmd_customer_list)
        
        add_parser = customer_subparsers.add_parser('add', help='Добавить клиента')
        add_parser.add_argument('--name', required=True)
        add_parser.add_argument('--phone', default='')
        add_parser.add_argument('--address', default='')
        add_parser.set_defaults(func=self._cmd_customer_add)
        
        # order
        order_parser = subparsers.add_parser('order', help='Управление заказами')
        order_subparsers = order_parser.add_subparsers(dest='action')
        
        order_list_parser = order_subparsers.add_parser('list', help='Список заказов')
        order_list_parser.add_argument('--status', choices=ORDER_STATUSES)
        order_list_parser.set_defaults(func=self._cmd_order_list)
        
        return parser
    
    def _cmd_report(self, args):
        print("\n" + "="*60)
        print(" ОТЧЁТ ПО ДОСТАВКЕ")
        print("="*60)
        
        print("\n Количество заказов по статусам:")
        stats = self.db.get_orders_count_by_status()
        emoji = {"новый": "", "в доставке": "", "выполнен": "", "отменён": ""}
        for status, count in stats.items():
            print(f"   {emoji.get(status, '')} {status}: {count} шт.")
        
        print("\n Топ-3 клиента по сумме заказов:")
        top_customers = self.db.get_top_customers(3)
        for i, cust in enumerate(top_customers, 1):
            print(f"   {i}. {cust['name']} - {cust['total_spent']:.2f} руб. ({cust['orders_count']} заказов)")
        
        revenue = self.db.get_revenue_by_period(args.period)
        period_names = {'day': 'день', 'week': 'неделю', 'month': 'месяц'}
        print(f"\n Выручка за {period_names[args.period]}: {revenue:.2f} руб.")
        print("\n" + "="*60)
    
    def _cmd_export(self, args):
        if args.file.endswith('.json'):
            self.exporter.export_to_json(args.file)
        elif args.file.endswith('.xml'):
            self.exporter.export_to_xml(args.file)
        else:
            print(" Используйте .json или .xml")
    
    def _cmd_import(self, args):
        if args.file.endswith('.json'):
            self.exporter.import_from_json(args.file)
        elif args.file.endswith('.xml'):
            self.exporter.import_from_xml(args.file)
        else:
            print(" Используйте .json или .xml")
    
    def _cmd_customer_list(self, args):
        customers = self.db.get_all_customers()
        if not customers:
            print(" Нет клиентов")
            return
        print("\n СПИСОК КЛИЕНТОВ:")
        print("-" * 70)
        print(f"{'ID':<5} {'Имя':<25} {'Телефон':<15} {'Адрес':<25}")
        print("-" * 70)
        for c in customers:
            print(f"{c.id:<5} {c.name[:24]:<25} {c.phone[:14]:<15} {c.address[:24]:<25}")
        print(f"\nВсего: {len(customers)} клиентов\n")
    
    def _cmd_customer_add(self, args):
        customer = Customer(id=None, name=args.name, phone=args.phone, address=args.address)
        customer_id = self.db.create_customer(customer)
        print(f" Клиент '{args.name}' добавлен с ID={customer_id}")
    
    def _cmd_order_list(self, args):
        orders = self.db.get_all_orders(status=args.status)
        if not orders:
            print(" Нет заказов")
            return
        print(f"\n СПИСОК ЗАКАЗОВ" + (f" (статус: {args.status})" if args.status else ""))
        print("-" * 90)
        print(f"{'ID':<5} {'Дата':<12} {'Клиент':<20} {'Статус':<12} {'Сумма':<10}")
        print("-" * 90)
        for order in orders:
            print(f"{order.id:<5} {order.order_date:<12} {order.customer_name[:19]:<20} "
                  f"{order.status:<12} {order.total:<10.2f}")
        print(f"\nВсего: {len(orders)} заказов\n")

def main():
    cli = DeliveryCLI()
    cli.run()

if __name__ == '__main__':
    main()