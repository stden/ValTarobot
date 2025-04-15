#!/bin/bash
# Скрипт для создания или использования существующего инстанса EC2 с настройками для Tarot Bot

# Устанавливаем переменные
INSTANCE_NAME="tarot-bot-server"
INSTANCE_TYPE="t2.micro"
AMI_ID="ami-04a81a99f5eb7efa4"  # Amazon Linux 2023
KEY_NAME="tarot-bot-key"
SECURITY_GROUP_NAME="tarot-bot-sg"
VPC_ID=$(aws ec2 describe-vpcs --query "Vpcs[0].VpcId" --output text)

# Создаем ключевую пару, если её нет
if ! aws ec2 describe-key-pairs --key-names "$KEY_NAME" > /dev/null 2>&1; then
    echo "Creating key pair: $KEY_NAME"
    aws ec2 create-key-pair --key-name "$KEY_NAME" --query "KeyMaterial" --output text > "${KEY_NAME}.pem"
    chmod 400 "${KEY_NAME}.pem"
    echo "Key pair created and saved to ${KEY_NAME}.pem"
else
    echo "Key pair $KEY_NAME already exists"
fi

# Создаем группу безопасности, если её нет
if ! aws ec2 describe-security-groups --group-names "$SECURITY_GROUP_NAME" > /dev/null 2>&1; then
    echo "Creating security group: $SECURITY_GROUP_NAME"
    SECURITY_GROUP_ID=$(aws ec2 create-security-group \
        --group-name "$SECURITY_GROUP_NAME" \
        --description "Security group for Tarot Bot" \
        --vpc-id "$VPC_ID" \
        --output text --query "GroupId")
    
    # Добавляем правила безопасности
    aws ec2 authorize-security-group-ingress \
        --group-id "$SECURITY_GROUP_ID" \
        --protocol tcp \
        --port 22 \
        --cidr 0.0.0.0/0
    
    aws ec2 authorize-security-group-ingress \
        --group-id "$SECURITY_GROUP_ID" \
        --protocol tcp \
        --port 80 \
        --cidr 0.0.0.0/0
    
    aws ec2 authorize-security-group-ingress \
        --group-id "$SECURITY_GROUP_ID" \
        --protocol tcp \
        --port 443 \
        --cidr 0.0.0.0/0
    
    # Добавляем порт для FastAPI
    aws ec2 authorize-security-group-ingress \
        --group-id "$SECURITY_GROUP_ID" \
        --protocol tcp \
        --port 8000 \
        --cidr 0.0.0.0/0

    echo "Security group created: $SECURITY_GROUP_ID"
else
    echo "Security group $SECURITY_GROUP_NAME already exists"
    SECURITY_GROUP_ID=$(aws ec2 describe-security-groups --group-names "$SECURITY_GROUP_NAME" --query "SecurityGroups[0].GroupId" --output text)
fi

# Проверяем наличие существующего инстанса
EXISTING_INSTANCE_ID=$(aws ec2 describe-instances \
    --filters "Name=tag:Name,Values=$INSTANCE_NAME" "Name=instance-state-name,Values=running,stopped" \
    --query "Reservations[*].Instances[*].InstanceId" \
    --output text | head -n 1)

if [ -n "$EXISTING_INSTANCE_ID" ]; then
    echo "Found existing instance: $EXISTING_INSTANCE_ID"
    
    # Проверяем, запущен ли инстанс
    INSTANCE_STATE=$(aws ec2 describe-instances \
        --instance-ids "$EXISTING_INSTANCE_ID" \
        --query "Reservations[0].Instances[0].State.Name" \
        --output text)
    
    if [ "$INSTANCE_STATE" = "stopped" ]; then
        echo "Instance is stopped. Starting instance..."
        aws ec2 start-instances --instance-ids "$EXISTING_INSTANCE_ID"
        echo "Waiting for instance to start..."
        aws ec2 wait instance-running --instance-ids "$EXISTING_INSTANCE_ID"
    fi
    
    INSTANCE_ID=$EXISTING_INSTANCE_ID
else
    # Создаем новый инстанс EC2
    echo "Creating new EC2 instance: $INSTANCE_NAME"
    INSTANCE_ID=$(aws ec2 run-instances \
        --image-id "$AMI_ID" \
        --instance-type "$INSTANCE_TYPE" \
        --key-name "$KEY_NAME" \
        --security-group-ids "$SECURITY_GROUP_ID" \
        --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=$INSTANCE_NAME}]" \
        --query "Instances[0].InstanceId" \
        --output text)

    echo "Waiting for instance to be running..."
    aws ec2 wait instance-running --instance-ids "$INSTANCE_ID"
fi

# Получаем публичный IP-адрес
PUBLIC_IP=$(aws ec2 describe-instances \
    --instance-ids "$INSTANCE_ID" \
    --query "Reservations[0].Instances[0].PublicIpAddress" \
    --output text)

echo "EC2 instance ready!"
echo "Instance ID: $INSTANCE_ID"
echo "Public IP: $PUBLIC_IP"
echo "To connect to your instance:"
echo "ssh -i ${KEY_NAME}.pem ec2-user@$PUBLIC_IP"

# Сохраняем IP-адрес в файл для использования в других скриптах
echo "$PUBLIC_IP" > instance_ip.txt

echo "Instance IP saved to instance_ip.txt"