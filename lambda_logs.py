#!/usr/bin/env python3
"""
Утилита для получения, анализа и мониторинга логов AWS Lambda функций.
Позволяет просматривать, фильтровать и сохранять логи из CloudWatch Logs.
"""
import argparse
import boto3
import json
import logging
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from botocore.exceptions import ClientError
from tabulate import tabulate

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class LambdaLogsFetcher:
    """Класс для получения и анализа логов Lambda функций из CloudWatch."""
    
    def __init__(self, region=None, profile=None):
        """
        Инициализирует объект для работы с логами Lambda.
        
        Args:
            region (str, optional): AWS регион. По умолчанию используется значение из конфигурации AWS.
            profile (str, optional): Имя профиля AWS. По умолчанию используется профиль по умолчанию.
        """
        session = boto3.Session(profile_name=profile, region_name=region)
        self.logs_client = session.client('logs')
        self.lambda_client = session.client('lambda')
    
    def get_lambda_functions(self):
        """
        Получает список всех Lambda функций в аккаунте.
        
        Returns:
            list: Список словарей с информацией о Lambda функциях
        """
        functions = []
        marker = None
        
        while True:
            if marker:
                response = self.lambda_client.list_functions(Marker=marker)
            else:
                response = self.lambda_client.list_functions()
            
            functions.extend(response.get('Functions', []))
            
            marker = response.get('NextMarker')
            if not marker:
                break
        
        return functions
    
    def get_log_streams(self, log_group_name, limit=10, start_time=None, end_time=None, descending=True):
        """
        Получает список потоков логов для заданной группы логов.
        
        Args:
            log_group_name (str): Имя группы логов
            limit (int, optional): Максимальное количество потоков для возврата. По умолчанию 10.
            start_time (datetime, optional): Начальное время для фильтрации
            end_time (datetime, optional): Конечное время для фильтрации
            descending (bool, optional): Сортировка по убыванию времени (сначала новые). По умолчанию True.
            
        Returns:
            list: Список словарей с информацией о потоках логов
        """
        kwargs = {
            'logGroupName': log_group_name,
            'orderBy': 'LastEventTime',
            'descending': descending,
            'limit': limit
        }
        
        if start_time:
            kwargs['startTime'] = int(start_time.timestamp() * 1000)
        if end_time:
            kwargs['endTime'] = int(end_time.timestamp() * 1000)
        
        try:
            response = self.logs_client.describe_log_streams(**kwargs)
            return response.get('logStreams', [])
        except ClientError as e:
            logger.error(f"Ошибка при получении потоков логов: {e}")
            return []
    
    def get_log_events(self, log_group_name, log_stream_name, start_time=None, end_time=None, limit=1000):
        """
        Получает события логов из заданного потока логов.
        
        Args:
            log_group_name (str): Имя группы логов
            log_stream_name (str): Имя потока логов
            start_time (datetime, optional): Начальное время для фильтрации
            end_time (datetime, optional): Конечное время для фильтрации
            limit (int, optional): Максимальное количество событий для возврата. По умолчанию 1000.
            
        Returns:
            list: Список словарей с событиями логов
        """
        kwargs = {
            'logGroupName': log_group_name,
            'logStreamName': log_stream_name,
            'limit': limit,
            'startFromHead': True
        }
        
        if start_time:
            kwargs['startTime'] = int(start_time.timestamp() * 1000)
        if end_time:
            kwargs['endTime'] = int(end_time.timestamp() * 1000)
        
        try:
            response = self.logs_client.get_log_events(**kwargs)
            return response.get('events', [])
        except ClientError as e:
            logger.error(f"Ошибка при получении событий логов: {e}")
            return []
    
    def filter_log_events(self, log_group_name, filter_pattern='', start_time=None, end_time=None, limit=1000):
        """
        Выполняет фильтрацию логов по шаблону.
        
        Args:
            log_group_name (str): Имя группы логов
            filter_pattern (str, optional): Шаблон фильтрации в формате CloudWatch Logs. По умолчанию ''.
            start_time (datetime, optional): Начальное время для фильтрации
            end_time (datetime, optional): Конечное время для фильтрации
            limit (int, optional): Максимальное количество событий для возврата. По умолчанию 1000.
            
        Returns:
            list: Список словарей с событиями логов, подходящими под фильтр
        """
        kwargs = {
            'logGroupName': log_group_name,
            'filterPattern': filter_pattern,
            'limit': limit
        }
        
        if start_time:
            kwargs['startTime'] = int(start_time.timestamp() * 1000)
        if end_time:
            kwargs['endTime'] = int(end_time.timestamp() * 1000)
        
        events = []
        next_token = None
        
        while True:
            if next_token:
                kwargs['nextToken'] = next_token
            
            try:
                response = self.logs_client.filter_log_events(**kwargs)
                events.extend(response.get('events', []))
                
                next_token = response.get('nextToken')
                if not next_token or len(events) >= limit:
                    break
            except ClientError as e:
                logger.error(f"Ошибка при фильтрации логов: {e}")
                break
        
        return events[:limit]
    
    def tail_log_group(self, log_group_name, filter_pattern='', interval=2):
        """
        Непрерывно отслеживает логи в группе логов (аналог tail -f).
        
        Args:
            log_group_name (str): Имя группы логов
            filter_pattern (str, optional): Шаблон фильтрации в формате CloudWatch Logs. По умолчанию ''.
            interval (int, optional): Интервал между опросами в секундах. По умолчанию 2.
        """
        last_timestamp = int(datetime.now(timezone.utc).timestamp() * 1000)
        
        try:
            print(f"Отслеживание логов для {log_group_name}. Нажмите Ctrl+C для остановки.\n")
            
            while True:
                try:
                    events = self.filter_log_events(
                        log_group_name=log_group_name,
                        filter_pattern=filter_pattern,
                        start_time=datetime.fromtimestamp(last_timestamp / 1000, timezone.utc),
                        limit=100
                    )
                    
                    for event in events:
                        timestamp = event.get('timestamp')
                        if timestamp > last_timestamp:
                            last_timestamp = timestamp
                            event_time = datetime.fromtimestamp(timestamp / 1000, timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
                            message = event.get('message', '').strip()
                            print(f"[{event_time}] {message}")
                    
                    time.sleep(interval)
                except KeyboardInterrupt:
                    print("\nОтслеживание остановлено.")
                    break
        except Exception as e:
            logger.error(f"Ошибка при отслеживании логов: {e}")
    
    def analyze_logs(self, log_group_name, hours=24, pattern='ERROR|WARN|Exception|Failed|Timeout'):
        """
        Анализирует логи за указанный период и выявляет ошибки и предупреждения.
        
        Args:
            log_group_name (str): Имя группы логов
            hours (int, optional): Количество часов для анализа. По умолчанию 24.
            pattern (str, optional): Шаблон для поиска ошибок. По умолчанию 'ERROR|WARN|Exception|Failed|Timeout'.
            
        Returns:
            dict: Словарь со статистикой по ошибкам и предупреждениям
        """
        start_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        
        try:
            print(f"Анализ логов за последние {hours} часов в {log_group_name}...")
            
            # Получаем события логов с ошибками и предупреждениями
            events = self.filter_log_events(
                log_group_name=log_group_name,
                filter_pattern=pattern,
                start_time=start_time,
                limit=5000
            )
            
            if not events:
                print("Ошибок и предупреждений не найдено.")
                return {}
            
            # Статистика по типам ошибок
            error_stats = {}
            error_count = 0
            warn_count = 0
            
            # Регулярные выражения для выделения типов ошибок
            error_re = re.compile(r'ERROR|Exception|Failed|Timeout')
            warn_re = re.compile(r'WARN|WARNING')
            
            for event in events:
                message = event.get('message', '')
                timestamp = datetime.fromtimestamp(event.get('timestamp', 0) / 1000, timezone.utc)
                
                # Определение типа сообщения
                if error_re.search(message):
                    error_count += 1
                    # Извлечение типа ошибки
                    error_type = "Unclassified Error"
                    
                    # Поиск типичных форматов сообщений об ошибках
                    for pattern in [
                        r'Error: (.*?)(?:\n|$)',
                        r'Exception: (.*?)(?:\n|$)',
                        r'([A-Za-z0-9]+Error:.*?)(?:\n|$)',
                        r'([A-Za-z0-9]+Exception:.*?)(?:\n|$)'
                    ]:
                        match = re.search(pattern, message)
                        if match:
                            error_type = match.group(1).strip()
                            break
                    
                    # Агрегация по типу ошибки
                    if error_type not in error_stats:
                        error_stats[error_type] = {
                            'count': 0,
                            'first_seen': timestamp,
                            'last_seen': timestamp,
                            'examples': []
                        }
                    
                    error_stats[error_type]['count'] += 1
                    error_stats[error_type]['last_seen'] = timestamp
                    
                    # Сохраняем несколько примеров сообщений для каждого типа ошибки
                    if len(error_stats[error_type]['examples']) < 3:
                        error_stats[error_type]['examples'].append(message.strip())
                
                elif warn_re.search(message):
                    warn_count += 1
            
            # Формирование отчета
            print(f"\nНайдено {error_count} ошибок и {warn_count} предупреждений.\n")
            
            if error_stats:
                print("Топ ошибок по типам:")
                
                # Сортировка ошибок по количеству
                sorted_errors = sorted(
                    error_stats.items(), 
                    key=lambda x: x[1]['count'], 
                    reverse=True
                )
                
                for error_type, stats in sorted_errors:
                    print(f"\n{error_type}: {stats['count']} случаев")
                    print(f"  Первое появление: {stats['first_seen'].strftime('%Y-%m-%d %H:%M:%S')}")
                    print(f"  Последнее появление: {stats['last_seen'].strftime('%Y-%m-%d %H:%M:%S')}")
                    
                    if stats['examples']:
                        print("  Пример:")
                        for i, example in enumerate(stats['examples']):
                            print(f"    {i+1}. {example[:150]}...")
            
            return {
                'error_count': error_count,
                'warn_count': warn_count,
                'error_types': error_stats
            }
        
        except Exception as e:
            logger.error(f"Ошибка при анализе логов: {e}")
            return {}
    
    def save_logs(self, log_group_name, output_file, hours=24, filter_pattern=''):
        """
        Сохраняет логи в файл.
        
        Args:
            log_group_name (str): Имя группы логов
            output_file (str): Путь к выходному файлу
            hours (int, optional): Количество часов для выгрузки. По умолчанию 24.
            filter_pattern (str, optional): Шаблон фильтрации. По умолчанию ''.
            
        Returns:
            bool: True, если логи успешно сохранены, иначе False
        """
        start_time = datetime.now(timezone.utc) - timedelta(hours=hours)
        
        try:
            print(f"Сохранение логов за последние {hours} часов из {log_group_name}...")
            
            events = self.filter_log_events(
                log_group_name=log_group_name,
                filter_pattern=filter_pattern,
                start_time=start_time,
                limit=10000
            )
            
            if not events:
                print("Нет логов для сохранения.")
                return False
            
            with open(output_file, 'w', encoding='utf-8') as f:
                for event in events:
                    timestamp = datetime.fromtimestamp(event.get('timestamp', 0) / 1000, timezone.utc)
                    time_str = timestamp.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
                    message = event.get('message', '').strip()
                    f.write(f"[{time_str}] {message}\n")
            
            print(f"Логи сохранены в файл: {output_file}")
            return True
        
        except Exception as e:
            logger.error(f"Ошибка при сохранении логов: {e}")
            return False

def parse_time(time_str):
    """
    Преобразует строку времени в объект datetime.
    
    Args:
        time_str (str): Строка времени в формате 'YYYY-MM-DD', 'YYYY-MM-DD HH:MM:SS' или 'XhYmZs'
        
    Returns:
        datetime: Объект datetime или None в случае ошибки
    """
    try:
        # Проверка формата 'XhYmZs' (например, '24h', '30m', '1h30m', '2h45m30s')
        if any(x in time_str for x in ['h', 'm', 's']):
            hours = re.search(r'(\d+)h', time_str)
            minutes = re.search(r'(\d+)m', time_str)
            seconds = re.search(r'(\d+)s', time_str)
            
            delta = timedelta(
                hours=int(hours.group(1)) if hours else 0,
                minutes=int(minutes.group(1)) if minutes else 0,
                seconds=int(seconds.group(1)) if seconds else 0
            )
            
            return datetime.now(timezone.utc) - delta
        
        # Проверка формата 'YYYY-MM-DD' или 'YYYY-MM-DD HH:MM:SS'
        if len(time_str) == 10:  # YYYY-MM-DD
            return datetime.strptime(time_str, '%Y-%m-%d').replace(tzinfo=timezone.utc)
        else:  # YYYY-MM-DD HH:MM:SS
            return datetime.strptime(time_str, '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
    
    except Exception as e:
        logger.error(f"Ошибка при разборе времени '{time_str}': {e}")
        return None

def main():
    """Основная функция."""
    parser = argparse.ArgumentParser(description='Утилита для работы с логами AWS Lambda функций')
    parser.add_argument('--region', help='AWS регион', default=None)
    parser.add_argument('--profile', help='Имя профиля AWS', default=None)
    
    subparsers = parser.add_subparsers(dest='command', help='Команда')
    
    # Команда 'list' - отображает список Lambda функций
    list_parser = subparsers.add_parser('list', help='Вывести список Lambda функций')
    
    # Команда 'tail' - отслеживает логи в реальном времени
    tail_parser = subparsers.add_parser('tail', help='Отслеживать логи в реальном времени')
    tail_parser.add_argument('--function', '-f', required=True, help='Имя Lambda функции')
    tail_parser.add_argument('--filter', help='Шаблон фильтрации логов', default='')
    tail_parser.add_argument('--interval', type=int, help='Интервал обновления в секундах', default=2)
    
    # Команда 'get' - получает логи за определенный период
    get_parser = subparsers.add_parser('get', help='Получить логи за определенный период')
    get_parser.add_argument('--function', '-f', required=True, help='Имя Lambda функции')
    get_parser.add_argument('--start', help='Начальное время (YYYY-MM-DD [HH:MM:SS] или относительное время, например, 24h)')
    get_parser.add_argument('--end', help='Конечное время (YYYY-MM-DD [HH:MM:SS])')
    get_parser.add_argument('--hours', type=int, help='Количество часов для выборки логов', default=24)
    get_parser.add_argument('--limit', type=int, help='Максимальное количество событий', default=100)
    get_parser.add_argument('--filter', help='Шаблон фильтрации логов', default='')
    get_parser.add_argument('--output', '-o', help='Файл для сохранения логов')
    
    # Команда 'analyze' - анализирует логи на наличие ошибок
    analyze_parser = subparsers.add_parser('analyze', help='Анализировать логи на наличие ошибок')
    analyze_parser.add_argument('--function', '-f', required=True, help='Имя Lambda функции')
    analyze_parser.add_argument('--hours', type=int, help='Количество часов для анализа', default=24)
    analyze_parser.add_argument('--pattern', help='Шаблон для поиска ошибок', default='ERROR|WARN|Exception|Failed|Timeout')
    
    args = parser.parse_args()
    
    # Если команда не указана, выводим справку
    if not args.command:
        parser.print_help()
        return
    
    logs_fetcher = LambdaLogsFetcher(region=args.region, profile=args.profile)
    
    if args.command == 'list':
        functions = logs_fetcher.get_lambda_functions()
        if functions:
            # Подготовка данных для табличного вывода
            table_data = []
            for fn in functions:
                name = fn.get('FunctionName', '')
                runtime = fn.get('Runtime', '')
                memory = fn.get('MemorySize', 0)
                timeout = fn.get('Timeout', 0)
                last_modified = fn.get('LastModified', '').split('.')[0]  # Удаляем миллисекунды
                
                table_data.append([name, runtime, f"{memory} MB", f"{timeout} sec", last_modified])
            
            # Вывод в виде таблицы
            headers = ["Function Name", "Runtime", "Memory", "Timeout", "Last Modified"]
            print(tabulate(table_data, headers=headers, tablefmt="grid"))
            print(f"\nВсего функций: {len(functions)}")
        else:
            print("Lambda функции не найдены")
    
    elif args.command == 'tail':
        log_group_name = f"/aws/lambda/{args.function}"
        logs_fetcher.tail_log_group(log_group_name, args.filter, args.interval)
    
    elif args.command == 'get':
        log_group_name = f"/aws/lambda/{args.function}"
        
        start_time = None
        end_time = None
        
        if args.start:
            start_time = parse_time(args.start)
        else:
            start_time = datetime.now(timezone.utc) - timedelta(hours=args.hours)
        
        if args.end:
            end_time = parse_time(args.end)
        
        if start_time and (not args.output):
            events = logs_fetcher.filter_log_events(
                log_group_name=log_group_name,
                filter_pattern=args.filter,
                start_time=start_time,
                end_time=end_time,
                limit=args.limit
            )
            
            if events:
                for event in events:
                    timestamp = datetime.fromtimestamp(event.get('timestamp', 0) / 1000, timezone.utc)
                    time_str = timestamp.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
                    message = event.get('message', '').strip()
                    print(f"[{time_str}] {message}")
                
                print(f"\nВсего событий: {len(events)}")
            else:
                print("События не найдены")
        
        if args.output:
            logs_fetcher.save_logs(
                log_group_name=log_group_name,
                output_file=args.output,
                hours=args.hours if not args.start else None,
                filter_pattern=args.filter
            )
    
    elif args.command == 'analyze':
        log_group_name = f"/aws/lambda/{args.function}"
        logs_fetcher.analyze_logs(log_group_name, args.hours, args.pattern)

if __name__ == "__main__":
    main()