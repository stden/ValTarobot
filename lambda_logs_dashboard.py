#!/usr/bin/env python3
"""
Интерактивный дашборд для мониторинга и анализа логов AWS Lambda функций.
Визуализирует статистику ошибок, предупреждений и производительности.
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
from collections import defaultdict, Counter
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from tabulate import tabulate
from botocore.exceptions import ClientError
from lambda_logs import LambdaLogsFetcher

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class LambdaLogsDashboard:
    """Интерактивный дашборд для анализа логов Lambda."""

    def __init__(self, lambda_functions, region=None, profile=None, hours=24):
        """
        Инициализирует дашборд для работы с логами Lambda.
        
        Args:
            lambda_functions (list): Список имен Lambda функций для мониторинга
            region (str, optional): AWS регион
            profile (str, optional): Имя профиля AWS
            hours (int, optional): Количество часов для анализа логов. По умолчанию 24.
        """
        self.lambda_functions = lambda_functions
        self.region = region
        self.profile = profile
        self.hours = hours
        self.logs_fetcher = LambdaLogsFetcher(region=region, profile=profile)
        
        # Статистика для всех функций
        self.stats = {}
        
        # AWS клиенты
        session = boto3.Session(profile_name=profile, region_name=region)
        self.cloudwatch = session.client('cloudwatch')
        self.lambda_client = session.client('lambda')
    
    def collect_error_stats(self):
        """
        Собирает статистику по ошибкам для всех функций.
        
        Returns:
            dict: Словарь со статистикой ошибок по функциям
        """
        error_stats = {}
        
        for function_name in self.lambda_functions:
            log_group_name = f"/aws/lambda/{function_name}"
            
            print(f"Анализ логов для функции {function_name}...")
            
            try:
                # Получение данных через CloudWatch Logs
                stats = self.logs_fetcher.analyze_logs(log_group_name, self.hours, return_only=True)
                
                if stats:
                    error_stats[function_name] = stats
                    print(f"  - Ошибок: {stats.get('error_count', 0)}")
                    print(f"  - Предупреждений: {stats.get('warn_count', 0)}")
                else:
                    print(f"  - Нет данных")
            except Exception as e:
                logger.error(f"Ошибка при сборе статистики для {function_name}: {e}")
        
        return error_stats
    
    def collect_performance_metrics(self):
        """
        Собирает метрики производительности Lambda функций.
        
        Returns:
            dict: Словарь с метриками производительности по функциям
        """
        performance_metrics = {}
        
        for function_name in self.lambda_functions:
            print(f"Получение метрик производительности для функции {function_name}...")
            
            metrics = {}
            
            try:
                end_time = datetime.now(timezone.utc)
                start_time = end_time - timedelta(hours=self.hours)
                
                # Метрика: Invocations (количество вызовов)
                invocations = self.cloudwatch.get_metric_statistics(
                    Namespace='AWS/Lambda',
                    MetricName='Invocations',
                    Dimensions=[
                        {
                            'Name': 'FunctionName',
                            'Value': function_name
                        },
                    ],
                    StartTime=start_time,
                    EndTime=end_time,
                    Period=3600,  # 1 час
                    Statistics=['Sum']
                )
                
                # Метрика: Errors (количество ошибок)
                errors = self.cloudwatch.get_metric_statistics(
                    Namespace='AWS/Lambda',
                    MetricName='Errors',
                    Dimensions=[
                        {
                            'Name': 'FunctionName',
                            'Value': function_name
                        },
                    ],
                    StartTime=start_time,
                    EndTime=end_time,
                    Period=3600,  # 1 час
                    Statistics=['Sum']
                )
                
                # Метрика: Duration (длительность выполнения)
                duration = self.cloudwatch.get_metric_statistics(
                    Namespace='AWS/Lambda',
                    MetricName='Duration',
                    Dimensions=[
                        {
                            'Name': 'FunctionName',
                            'Value': function_name
                        },
                    ],
                    StartTime=start_time,
                    EndTime=end_time,
                    Period=3600,  # 1 час
                    Statistics=['Average', 'Maximum']
                )
                
                # Метрика: Throttles (количество дросселирований)
                throttles = self.cloudwatch.get_metric_statistics(
                    Namespace='AWS/Lambda',
                    MetricName='Throttles',
                    Dimensions=[
                        {
                            'Name': 'FunctionName',
                            'Value': function_name
                        },
                    ],
                    StartTime=start_time,
                    EndTime=end_time,
                    Period=3600,  # 1 час
                    Statistics=['Sum']
                )
                
                # Обработка данных
                metrics['invocations'] = sum(point['Sum'] for point in invocations.get('Datapoints', []))
                metrics['errors'] = sum(point['Sum'] for point in errors.get('Datapoints', []))
                
                avg_durations = [point['Average'] for point in duration.get('Datapoints', [])]
                max_durations = [point['Maximum'] for point in duration.get('Datapoints', [])]
                
                metrics['avg_duration'] = np.mean(avg_durations) if avg_durations else 0
                metrics['max_duration'] = max(max_durations) if max_durations else 0
                
                metrics['throttles'] = sum(point['Sum'] for point in throttles.get('Datapoints', []))
                
                # Рассчитываем процент ошибок
                if metrics['invocations'] > 0:
                    metrics['error_rate'] = (metrics['errors'] / metrics['invocations']) * 100
                else:
                    metrics['error_rate'] = 0
                
                performance_metrics[function_name] = metrics
                
                print(f"  - Вызовов: {metrics['invocations']:.0f}")
                print(f"  - Ошибок: {metrics['errors']:.0f} ({metrics['error_rate']:.2f}%)")
                print(f"  - Средняя продолжительность: {metrics['avg_duration']:.2f} мс")
                print(f"  - Максимальная продолжительность: {metrics['max_duration']:.2f} мс")
                print(f"  - Дросселирований: {metrics['throttles']:.0f}")
            
            except Exception as e:
                logger.error(f"Ошибка при получении метрик для {function_name}: {e}")
                performance_metrics[function_name] = {
                    'invocations': 0,
                    'errors': 0,
                    'avg_duration': 0,
                    'max_duration': 0,
                    'throttles': 0,
                    'error_rate': 0
                }
        
        return performance_metrics
    
    def generate_dashboard(self, output_dir='.'):
        """
        Генерирует дашборд с визуализацией данных о функциях Lambda.
        
        Args:
            output_dir (str, optional): Директория для сохранения отчетов. По умолчанию текущая директория.
            
        Returns:
            dict: Итоговая статистика
        """
        # Создаем выходную директорию, если она не существует
        os.makedirs(output_dir, exist_ok=True)
        
        # Получаем статистику по ошибкам
        error_stats = self.collect_error_stats()
        
        # Получаем метрики производительности
        performance_metrics = self.collect_performance_metrics()
        
        # Объединяем все статистические данные
        for function_name in self.lambda_functions:
            self.stats[function_name] = {
                'error_stats': error_stats.get(function_name, {}),
                'performance_metrics': performance_metrics.get(function_name, {})
            }
        
        # Генерируем визуализации
        self._generate_error_charts(output_dir)
        self._generate_performance_charts(output_dir)
        
        # Создаем итоговый отчет в markdown
        self._generate_markdown_report(output_dir)
        
        # Создаем итоговый отчет в HTML для просмотра в браузере
        self._generate_html_report(output_dir)
        
        return self.stats
    
    def _generate_error_charts(self, output_dir):
        """
        Генерирует графики по ошибкам.
        
        Args:
            output_dir (str): Директория для сохранения графиков
        """
        # Данные для построения графиков
        function_names = []
        error_counts = []
        warn_counts = []
        
        for function_name, stats in self.stats.items():
            error_stats = stats.get('error_stats', {})
            
            function_names.append(function_name)
            error_counts.append(error_stats.get('error_count', 0))
            warn_counts.append(error_stats.get('warn_count', 0))
        
        if not function_names:
            logger.warning("Нет данных для построения графиков по ошибкам")
            return
        
        # Настройка размера графика
        plt.figure(figsize=(12, 6))
        
        # Создаем группированную гистограмму
        x = np.arange(len(function_names))
        width = 0.35
        
        fig, ax = plt.subplots(figsize=(12, 6))
        rects1 = ax.bar(x - width/2, error_counts, width, label='Ошибки')
        rects2 = ax.bar(x + width/2, warn_counts, width, label='Предупреждения')
        
        # Добавляем подписи, заголовок и легенду
        ax.set_ylabel('Количество')
        ax.set_title(f'Количество ошибок и предупреждений за последние {self.hours} часов')
        ax.set_xticks(x)
        ax.set_xticklabels(function_names, rotation=45, ha='right')
        ax.legend()
        
        # Добавляем значения над столбцами
        def autolabel(rects):
            for rect in rects:
                height = rect.get_height()
                ax.annotate(f'{height}',
                            xy=(rect.get_x() + rect.get_width() / 2, height),
                            xytext=(0, 3),  # 3 points vertical offset
                            textcoords="offset points",
                            ha='center', va='bottom')
        
        autolabel(rects1)
        autolabel(rects2)
        
        fig.tight_layout()
        
        # Сохраняем график
        plt.savefig(os.path.join(output_dir, 'lambda_errors.png'))
        plt.close()
    
    def _generate_performance_charts(self, output_dir):
        """
        Генерирует графики по производительности.
        
        Args:
            output_dir (str): Директория для сохранения графиков
        """
        # Данные для построения графиков
        function_names = []
        invocations = []
        error_rates = []
        avg_durations = []
        max_durations = []
        
        for function_name, stats in self.stats.items():
            performance_metrics = stats.get('performance_metrics', {})
            
            function_names.append(function_name)
            invocations.append(performance_metrics.get('invocations', 0))
            error_rates.append(performance_metrics.get('error_rate', 0))
            avg_durations.append(performance_metrics.get('avg_duration', 0))
            max_durations.append(performance_metrics.get('max_duration', 0))
        
        if not function_names:
            logger.warning("Нет данных для построения графиков по производительности")
            return
        
        # График количества вызовов
        plt.figure(figsize=(12, 6))
        plt.bar(function_names, invocations)
        plt.title(f'Количество вызовов за последние {self.hours} часов')
        plt.xlabel('Функция')
        plt.ylabel('Количество вызовов')
        plt.xticks(rotation=45, ha='right')
        for i, v in enumerate(invocations):
            plt.text(i, v + 0.1, f"{v:.0f}", ha='center')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'lambda_invocations.png'))
        plt.close()
        
        # График процента ошибок
        plt.figure(figsize=(12, 6))
        plt.bar(function_names, error_rates)
        plt.title(f'Процент ошибок за последние {self.hours} часов')
        plt.xlabel('Функция')
        plt.ylabel('Процент ошибок (%)')
        plt.xticks(rotation=45, ha='right')
        for i, v in enumerate(error_rates):
            plt.text(i, v + 0.1, f"{v:.2f}%", ha='center')
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'lambda_error_rates.png'))
        plt.close()
        
        # График средней и максимальной продолжительности
        plt.figure(figsize=(12, 6))
        x = np.arange(len(function_names))
        width = 0.35
        
        fig, ax = plt.subplots(figsize=(12, 6))
        rects1 = ax.bar(x - width/2, avg_durations, width, label='Средняя')
        rects2 = ax.bar(x + width/2, max_durations, width, label='Максимальная')
        
        ax.set_ylabel('Продолжительность (мс)')
        ax.set_title(f'Продолжительность выполнения за последние {self.hours} часов')
        ax.set_xticks(x)
        ax.set_xticklabels(function_names, rotation=45, ha='right')
        ax.legend()
        
        def autolabel(rects):
            for rect in rects:
                height = rect.get_height()
                ax.annotate(f'{height:.2f}',
                            xy=(rect.get_x() + rect.get_width() / 2, height),
                            xytext=(0, 3),
                            textcoords="offset points",
                            ha='center', va='bottom')
        
        autolabel(rects1)
        autolabel(rects2)
        
        fig.tight_layout()
        plt.savefig(os.path.join(output_dir, 'lambda_durations.png'))
        plt.close()
    
    def _generate_markdown_report(self, output_dir):
        """
        Создает отчет в формате Markdown.
        
        Args:
            output_dir (str): Директория для сохранения отчета
        """
        report_path = os.path.join(output_dir, 'lambda_report.md')
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(f"# Отчет о работе Lambda функций за последние {self.hours} часов\n\n")
            f.write(f"*Дата генерации: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n\n")
            
            f.write("## Сводная информация\n\n")
            
            # Таблица с основными метриками
            f.write("| Функция | Вызовов | Ошибок | % ошибок | Средняя длительность (мс) | Макс. длительность (мс) | Дросселирований |\n")
            f.write("|---------|---------|--------|----------|---------------------------|-------------------------|------------------|\n")
            
            for function_name, stats in self.stats.items():
                metrics = stats.get('performance_metrics', {})
                
                f.write(f"| {function_name} | {metrics.get('invocations', 0):.0f} | {metrics.get('errors', 0):.0f} | {metrics.get('error_rate', 0):.2f}% | {metrics.get('avg_duration', 0):.2f} | {metrics.get('max_duration', 0):.2f} | {metrics.get('throttles', 0):.0f} |\n")
            
            f.write("\n## Графики\n\n")
            
            f.write("### Ошибки и предупреждения\n\n")
            f.write("![Ошибки и предупреждения](lambda_errors.png)\n\n")
            
            f.write("### Количество вызовов\n\n")
            f.write("![Количество вызовов](lambda_invocations.png)\n\n")
            
            f.write("### Процент ошибок\n\n")
            f.write("![Процент ошибок](lambda_error_rates.png)\n\n")
            
            f.write("### Продолжительность выполнения\n\n")
            f.write("![Продолжительность выполнения](lambda_durations.png)\n\n")
            
            f.write("## Подробная информация по ошибкам\n\n")
            
            for function_name, stats in self.stats.items():
                error_stats = stats.get('error_stats', {})
                error_types = error_stats.get('error_types', {})
                
                f.write(f"### {function_name}\n\n")
                
                if not error_types:
                    f.write("Нет ошибок за указанный период.\n\n")
                    continue
                
                f.write(f"Всего ошибок: {error_stats.get('error_count', 0)}\n")
                f.write(f"Всего предупреждений: {error_stats.get('warn_count', 0)}\n\n")
                
                f.write("#### Топ ошибок\n\n")
                
                for error_type, details in sorted(error_types.items(), key=lambda x: x[1]['count'], reverse=True):
                    f.write(f"**{error_type}**: {details['count']} случаев\n")
                    f.write(f"- Первое появление: {details['first_seen'].strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"- Последнее появление: {details['last_seen'].strftime('%Y-%m-%d %H:%M:%S')}\n")
                    
                    if details.get('examples'):
                        f.write("- Примеры:\n")
                        for i, example in enumerate(details['examples']):
                            f.write(f"  - {example[:150]}...\n")
                    
                    f.write("\n")
                
                f.write("\n")
        
        logger.info(f"Отчет сохранен в {report_path}")
    
    def _generate_html_report(self, output_dir):
        """
        Создает отчет в формате HTML.
        
        Args:
            output_dir (str): Директория для сохранения отчета
        """
        report_path = os.path.join(output_dir, 'lambda_report.html')
        
        # Используем pandas для создания HTML-таблиц
        # Таблица с основными метриками
        metrics_data = []
        
        for function_name, stats in self.stats.items():
            metrics = stats.get('performance_metrics', {})
            
            metrics_data.append({
                'Функция': function_name,
                'Вызовов': f"{metrics.get('invocations', 0):.0f}",
                'Ошибок': f"{metrics.get('errors', 0):.0f}",
                '% ошибок': f"{metrics.get('error_rate', 0):.2f}%",
                'Средняя длительность (мс)': f"{metrics.get('avg_duration', 0):.2f}",
                'Макс. длительность (мс)': f"{metrics.get('max_duration', 0):.2f}",
                'Дросселирований': f"{metrics.get('throttles', 0):.0f}"
            })
        
        metrics_df = pd.DataFrame(metrics_data)
        
        # Создаем HTML-отчет
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write('<!DOCTYPE html>\n')
            f.write('<html lang="ru">\n')
            f.write('<head>\n')
            f.write('    <meta charset="UTF-8">\n')
            f.write('    <meta name="viewport" content="width=device-width, initial-scale=1.0">\n')
            f.write(f'    <title>Отчет о работе Lambda функций за {self.hours} часов</title>\n')
            f.write('    <style>\n')
            f.write('        body { font-family: Arial, sans-serif; margin: 20px; }\n')
            f.write('        h1, h2, h3 { color: #333; }\n')
            f.write('        table { border-collapse: collapse; width: 100%; margin-bottom: 20px; }\n')
            f.write('        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }\n')
            f.write('        th { background-color: #f2f2f2; }\n')
            f.write('        tr:nth-child(even) { background-color: #f9f9f9; }\n')
            f.write('        .error-type { font-weight: bold; margin-top: 10px; }\n')
            f.write('        .error-details { margin-left: 20px; margin-bottom: 10px; }\n')
            f.write('        .error-example { font-family: monospace; background-color: #f5f5f5; padding: 5px; margin: 5px 0; border-left: 3px solid #ccc; }\n')
            f.write('        img { max-width: 100%; height: auto; margin: 10px 0; }\n')
            f.write('        .container { display: flex; flex-wrap: wrap; }\n')
            f.write('        .chart { flex: 1 1 600px; margin: 10px; }\n')
            f.write('    </style>\n')
            f.write('</head>\n')
            f.write('<body>\n')
            
            f.write(f'    <h1>Отчет о работе Lambda функций за последние {self.hours} часов</h1>\n')
            f.write(f'    <p><em>Дата генерации: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</em></p>\n')
            
            f.write('    <h2>Сводная информация</h2>\n')
            f.write(metrics_df.to_html(index=False))
            
            f.write('    <h2>Графики</h2>\n')
            f.write('    <div class="container">\n')
            f.write('        <div class="chart">\n')
            f.write('            <h3>Ошибки и предупреждения</h3>\n')
            f.write('            <img src="lambda_errors.png" alt="Ошибки и предупреждения">\n')
            f.write('        </div>\n')
            f.write('        <div class="chart">\n')
            f.write('            <h3>Количество вызовов</h3>\n')
            f.write('            <img src="lambda_invocations.png" alt="Количество вызовов">\n')
            f.write('        </div>\n')
            f.write('    </div>\n')
            
            f.write('    <div class="container">\n')
            f.write('        <div class="chart">\n')
            f.write('            <h3>Процент ошибок</h3>\n')
            f.write('            <img src="lambda_error_rates.png" alt="Процент ошибок">\n')
            f.write('        </div>\n')
            f.write('        <div class="chart">\n')
            f.write('            <h3>Продолжительность выполнения</h3>\n')
            f.write('            <img src="lambda_durations.png" alt="Продолжительность выполнения">\n')
            f.write('        </div>\n')
            f.write('    </div>\n')
            
            f.write('    <h2>Подробная информация по ошибкам</h2>\n')
            
            for function_name, stats in self.stats.items():
                error_stats = stats.get('error_stats', {})
                error_types = error_stats.get('error_types', {})
                
                f.write(f'    <h3>{function_name}</h3>\n')
                
                if not error_types:
                    f.write('    <p>Нет ошибок за указанный период.</p>\n')
                    continue
                
                f.write(f'    <p>Всего ошибок: {error_stats.get("error_count", 0)}</p>\n')
                f.write(f'    <p>Всего предупреждений: {error_stats.get("warn_count", 0)}</p>\n')
                
                f.write('    <h4>Топ ошибок</h4>\n')
                
                for error_type, details in sorted(error_types.items(), key=lambda x: x[1]['count'], reverse=True):
                    f.write(f'    <div class="error-type">{error_type}: {details["count"]} случаев</div>\n')
                    f.write('    <div class="error-details">\n')
                    f.write(f'        <div>Первое появление: {details["first_seen"].strftime("%Y-%m-%d %H:%M:%S")}</div>\n')
                    f.write(f'        <div>Последнее появление: {details["last_seen"].strftime("%Y-%m-%d %H:%M:%S")}</div>\n')
                    
                    if details.get('examples'):
                        f.write('        <div>Примеры:</div>\n')
                        for i, example in enumerate(details['examples']):
                            f.write(f'        <div class="error-example">{example[:150]}...</div>\n')
                    
                    f.write('    </div>\n')
            
            f.write('</body>\n')
            f.write('</html>\n')
        
        logger.info(f"HTML-отчет сохранен в {report_path}")

def main():
    """Основная функция."""
    parser = argparse.ArgumentParser(description='Дашборд для анализа логов AWS Lambda функций')
    parser.add_argument('--functions', '-f', nargs='+', required=True, help='Имена Lambda функций для анализа')
    parser.add_argument('--region', help='AWS регион', default=None)
    parser.add_argument('--profile', help='Имя профиля AWS', default=None)
    parser.add_argument('--hours', type=int, help='Количество часов для анализа', default=24)
    parser.add_argument('--output', '-o', help='Директория для сохранения отчетов', default='lambda_reports')
    
    args = parser.parse_args()
    
    dashboard = LambdaLogsDashboard(args.functions, args.region, args.profile, args.hours)
    stats = dashboard.generate_dashboard(args.output)
    
    print(f"\nОтчеты созданы в директории: {args.output}")
    print(f"Markdown-отчет: {os.path.join(args.output, 'lambda_report.md')}")
    print(f"HTML-отчет: {os.path.join(args.output, 'lambda_report.html')}")

if __name__ == "__main__":
    main()