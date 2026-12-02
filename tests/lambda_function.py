"""
Mock для lambda_function.py, используемый для тестирования.
"""

def lambda_handler(event, context):
    """
    Мок-обработчик для AWS Lambda.
    
    Args:
        event (dict): Событие AWS Lambda
        context (dict): Контекст AWS Lambda
        
    Returns:
        dict: Результат обработки запроса
    """
    return {
        "statusCode": 200,
        "body": '{"message": "Mock Lambda response"}'
    }
