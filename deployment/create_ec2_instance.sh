#!/bin/bash

# Скрипт для создания EC2 инстанса для Tarot Bot

# Проверка наличия AWS CLI
if ! command -v aws &> /dev/null; then
    echo "AWS CLI не установлен. Установите его с помощью pip install awscli и настройте с помощью aws configure."
    exit 1
fi

# Настройки (измените на свои)
EC2_INSTANCE_TYPE="t2.micro"  # Бесплатный уровень AWS
EC2_KEY_NAME="tarot-bot-key"  # Имя ключа для SSH доступа
EC2_SECURITY_GROUP="tarot-bot-sg"  # Имя группы безопасности
AMI_ID="ami-0c7217cdde317cfec"  # Ubuntu 22.04 LTS (проверьте актуальный AMI ID для вашего региона)
AWS_REGION="us-east-1"  # Регион AWS

# Получение ID VPC и подсети по умолчанию
VPC_ID=$(aws ec2 describe-vpcs --filters "Name=isDefault,Values=true" --query "Vpcs[0].VpcId" --output text --region $AWS_REGION)
SUBNET_ID=$(aws ec2 describe-subnets --filters "Name=vpc-id,Values=$VPC_ID" --query "Subnets[0].SubnetId" --output text --region $AWS_REGION)

echo "Используем VPC: $VPC_ID и подсеть: $SUBNET_ID"

# Создание группы безопасности
echo "Создание группы безопасности..."
SECURITY_GROUP_ID=$(aws ec2 create-security-group --group-name $EC2_SECURITY_GROUP --description "Security group for Tarot Bot" --vpc-id $VPC_ID --region $AWS_REGION --output text --query 'GroupId')

# Настройка правил группы безопасности
echo "Настройка правил группы безопасности..."
aws ec2 authorize-security-group-ingress --group-id $SECURITY_GROUP_ID --protocol tcp --port 22 --cidr 0.0.0.0/0 --region $AWS_REGION
aws ec2 authorize-security-group-ingress --group-id $SECURITY_GROUP_ID --protocol tcp --port 80 --cidr 0.0.0.0/0 --region $AWS_REGION
aws ec2 authorize-security-group-ingress --group-id $SECURITY_GROUP_ID --protocol tcp --port 443 --cidr 0.0.0.0/0 --region $AWS_REGION

# Создание ключевой пары для SSH (если её нет)
if ! aws ec2 describe-key-pairs --key-names $EC2_KEY_NAME --region $AWS_REGION &> /dev/null; then
    echo "Создание ключевой пары..."
    aws ec2 create-key-pair --key-name $EC2_KEY_NAME --query 'KeyMaterial' --output text --region $AWS_REGION > ${EC2_KEY_NAME}.pem
    chmod 400 ${EC2_KEY_NAME}.pem
    echo "Ключ сохранен в файле ${EC2_KEY_NAME}.pem"
else
    echo "Ключевая пара $EC2_KEY_NAME уже существует"
fi

# Создание инстанса EC2
echo "Создание EC2 инстанса..."
INSTANCE_ID=$(aws ec2 run-instances \
    --image-id $AMI_ID \
    --count 1 \
    --instance-type $EC2_INSTANCE_TYPE \
    --key-name $EC2_KEY_NAME \
    --security-group-ids $SECURITY_GROUP_ID \
    --subnet-id $SUBNET_ID \
    --region $AWS_REGION \
    --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=TarotBot}]' \
    --query 'Instances[0].InstanceId' \
    --output text)

echo "Ожидание запуска инстанса..."
aws ec2 wait instance-running --instance-ids $INSTANCE_ID --region $AWS_REGION

# Получение публичного DNS-имени или IP-адреса
PUBLIC_DNS=$(aws ec2 describe-instances --instance-ids $INSTANCE_ID --query 'Reservations[0].Instances[0].PublicDnsName' --output text --region $AWS_REGION)
PUBLIC_IP=$(aws ec2 describe-instances --instance-ids $INSTANCE_ID --query 'Reservations[0].Instances[0].PublicIpAddress' --output text --region $AWS_REGION)

echo "EC2 инстанс успешно создан!"
echo "ID инстанса: $INSTANCE_ID"
echo "Публичный DNS: $PUBLIC_DNS"
echo "Публичный IP: $PUBLIC_IP"
echo ""
echo "Для подключения к серверу используйте команду:"
echo "ssh -i ${EC2_KEY_NAME}.pem ubuntu@$PUBLIC_IP"
echo ""
echo "После подключения установите Tarot Bot с помощью скрипта setup.sh"