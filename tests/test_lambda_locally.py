#!/usr/bin/env python3
"""
Скрипт для локального тестирования Lambda функций.
Эмулирует вызов AWS Lambda через API Gateway.
"""
import argparse
import asyncio
import json
import logging
import os
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
from tests.lambda_function import lambda_handler

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class LambdaHttpHandler(BaseHTTPRequestHandler):
    """
    HTTP-обработчик для эмуляции API Gateway, вызывающего Lambda.
    """
    
    def do_POST(self):
        """Обрабатывает POST-запросы."""
        try:
            # Получаем данные запроса
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length).decode('utf-8')
            
            # Логируем запрос
            logger.info(f"Получен POST-запрос: {self.path}")
            logger.debug(f"Данные запроса: {post_data}")
            
            # Подготавливаем событие для Lambda
            event = {
                "path": self.path,
                "httpMethod": "POST",
                "headers": {
                    k: v for k, v in self.headers.items()
                },
                "queryStringParameters": {},
                "body": post_data,
                "isBase64Encoded": False
            }
            
            # Вызываем обработчик Lambda
            context = {}
            result = lambda_handler(event, context)
            
            # Отправляем ответ
            self.send_response(result.get("statusCode", 200))
            self.send_header("Content-type", "application/json")
            self.end_headers()
            
            # Отправляем тело ответа
            if "body" in result:
                self.wfile.write(result["body"].encode("utf-8"))
            
            # Логируем ответ
            logger.info(f"Отправлен ответ: {result.get('statusCode', 200)}")
            logger.debug(f"Тело ответа: {result.get('body', '')}")
            
        except Exception as e:
            logger.error(f"Ошибка при обработке запроса: {e}")
            self.send_response(500)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
    
    def do_GET(self):
        """Обрабатывает GET-запросы."""
        if self.path == "/health":
            # Проверка здоровья
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok"}).encode("utf-8"))
            return
        
        # Для остальных GET-запросов возвращаем информацию о сервере
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        
        info = {
            "service": "Lambda Local Emulator",
            "endpoints": {
                "POST /webhook": "Эмуляция вебхука Telegram",
                "GET /health": "Проверка здоровья сервера"
            },
            "usage": "Отправьте POST-запрос на /webhook с телом в формате JSON, соответствующим формату обновлений Telegram API."
        }
        
        self.wfile.write(json.dumps(info, ensure_ascii=False, indent=2).encode("utf-8"))
    
    def log_message(self, format, *args):
        """Отключаем стандартное логирование HTTP-сервера."""
        return

def run_server(port=8080, host="localhost"):
    """Запускает HTTP-сервер."""
    server_address = (host, port)
    httpd = HTTPServer(server_address, LambdaHttpHandler)
    
    logger.info(f"Запуск сервера на http://{host}:{port}")
    logger.info(f"Для тестирования вебхука отправьте POST-запрос на http://{host}:{port}/webhook")
    logger.info("Для остановки сервера нажмите Ctrl+C")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("Сервер остановлен")
        httpd.server_close()

def main():
    """Основная функция скрипта."""
    parser = argparse.ArgumentParser(description="Локальный эмулятор Lambda")
    
    parser.add_argument("--port", type=int, default=8080, help="Порт для HTTP-сервера")
    parser.add_argument("--host", default="localhost", help="Хост для HTTP-сервера")
    parser.add_argument("--debug", action="store_true", help="Включить отладочное логирование")
    
    args = parser.parse_args()
    
    # Устанавливаем уровень логирования
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Запускаем сервер
    run_server(args.port, args.host)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())