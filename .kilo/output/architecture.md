# Архитектура: Email Intelligence Bot

## 1. Системные компоненты и поток данных

### Компоненты системы

```
┌─────────────────────────────────────────────────────────────────────┐
│                     Email Intelligence Bot                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐     │
│  │  Polling      │───▶│  Email       │───▶│  NLP Engine     │     │
│  │  Service      │    │  Parser      │    │  (Claude API)   │     │
│  └──────────────┘    └──────────────┘    └──────────────────┘     │
│         │                     │                        │           │
│         │                     │                   ┌────▼─────┐    │
│         │                    ┌▼──────────┐        │  Cache   │    │
│         │                    │IMAP       │        │  (SQLite)│    │
│         │                    │Connection│        └──────────┘    │
│         │                    └──────────┘                         │
│         │                                                         │
│         ▼                                                         │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐     │
│  │  Task        │◀───│  Output      │◀───│  Recommendation  │     │
│  │  Scheduler   │    │  Formatter   │    │  Generator       │     │
│  └──────────────┘    └──────────────┘    └──────────────────┘     │
│         │                         │                                │
│         ▼                         ▼                                │
│  ┌──────────────┐          ┌──────────────┐                        │
│  │  Delivery     │          │  Delivery     │                        │
│  │  (ChatBot)   │          │  (Email)      │                        │
│  └──────────────┘          └──────────────┘                        │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Поток данных

1. **Polling Service** — периодический опрос IMAP сервера (каждые 5 минут)
2. **Email Parser** — парсинг входящих писем из MIME формата
3. **NLP Engine** — анализ содержимого через Claude API с контекстом из cache
4. **Recommendation Generator** — генерация рекомендаций на основе анализа
5. **Output Formatter** — форматирование рекомендаций для доставки
6. **Delivery Service** — отправка через корпоративный чат Express Bot или email с приложением

### Цикл работы

```
Poll (IMAP) → Parse Email → Extract Key Info → Analyze (Claude API)
    → Generate Recommendations → Format Output → Deliver (Chat/Email)
    → Mark as Processed → Wait for next poll cycle
```

## 2. Интеграция IMAP/SMTP

### Подключение к IMAP

```python
import imaplib
import email
from email.parser import BytesParser

class IMAPConnection:
    def __init__(self, config):
        self.server = config['imap']['server']
        self.port = config['imap']['port']
        self.username = config['imap']['username']
        # Пароль из secure storage (не в коде!)
    
    def connect(self):
        self.conn = imaplib.IMAP4_SSL(self.server, self.port)
        self.conn.login(self.username, self.password)
        return self.conn
    
    def fetch_recent_emails(self, since=5):
        """Получить письма за последние N минут"""
        mailbox = 'INBOX'
        self.conn.select(mailbox)
        
        # Поиск неиспеченных писем
        status, messages = self.conn.search(None, 'UNSEEN')
        if status != 'OK':
            raise Exception(f"IMAP search failed: {status}")
        
        email_ids = messages[0].split()
        recent_emails = []
        
        for email_id in email_ids[-10:]:  # Последние 10 писем
            status, msg_data = self.conn.fetch(email_id, '(RFC822)')
            if status == 'OK':
                raw_email = msg_data[0][1]
                msg = email.message_from_bytes(raw_email)
                recent_emails.append({
                    'id': email_id,
                    'from': msg['from'],
                    'to': msg['to'],
                    'subject': msg['subject'],
                    'date': msg['date'],
                    'body': self._extract_body(raw_email),
                    'attachments': self._extract_attachments(msg),
                    'is_read': False
                })
        
        return recent_emails
    
    def mark_as_read(self, email_id):
        """Пометить письмо как прочитанное"""
        self.conn.store(email_id, '+FLAGS', '\\Seen')
    
    def close(self):
        if self.conn:
            self.conn.logout()
```

### Подключение к SMTP (для исходящих)

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class SMTPClient:
    def __init__(self, config):
        self.server = config['smtp']['server']
        self.port = config['smtp']['port']
        self.username = config['smtp']['username']
    
    def send_email(self, to_address, subject, body, attachments=None):
        msg = MIMEMultipart()
        msg['From'] = self.username
        msg['To'] = to_address
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'html'))
        
        if attachments:
            for attachment in attachments:
                msg.attach(attachment)
        
        with smtplib.SMTP_SSL(self.server, self.port) as server:
            server.login(self.username, self.password)
            server.send_message(msg)
```

## 3. Структура конфигурации

### main.yaml — Основная конфигурация

```yaml
# Email Intelligence Bot Configuration
app:
  name: "Email Intelligence Bot"
  version: "1.0.0"
  language: "ru"
  environment: "production"  # development, production
  
# Polling configuration
polling:
  interval_seconds: 300      # Проверка каждые 5 минут
  max_emails_per_poll: 20    # Максимум писем за один цикл
  retry_attempts: 3          # Попытки при ошибке
  retry_delay_seconds: 60    # Задержка между попытками
  
# IMAP Configuration
imap:
  server: "imap.corporate-domain.ru"
  port: 993
  ssl: true
  username: "${IMAP_USERNAME}"     # Из environment variables
  password: "${IMAP_PASSWORD}"     # Из environment variables
  folder: "INBOX"                  # Корневая папка для чтения
  idle_timeout: 30                 # Таймаут idle соединения
  
# SMTP Configuration (для доставки через email)
smtp:
  enabled: true
  server: "smtp.corporate-domain.ru"
  port: 465
  ssl: true
  username: "${SMTP_USERNAME}"
  password: "${SMTP_PASSWORD}"
  sender_name: "AI Assistant"

# Claude API Configuration
claude:
  api_key: "${CLAUDE_API_KEY}"     # Из environment variables
  model: "claude-sonnet-4-20250514"
  max_tokens: 4096
  temperature: 0.3
  timeout_seconds: 30
  
# Cache Configuration (SQLite)
cache:
  enabled: true
  db_path: "./data/cache.db"
  ttl_hours: 24                    # Время жизни кеша в часах
  max_size_mb: 100                 # Максимальный размер базы данных
  
# ChatBot Express Configuration (для доставки через чат)
chatbot:
  enabled: true
  bot_token: "${EXPRESS_BOT_TOKEN}"     # Из environment variables
  webhook_url: "https://express-bot.corp/webhook"
  allowed_users: ["user@corp-domain.ru"]
  
# Delivery Configuration
delivery:
  primary_method: "chatbot"              # chatbot или email
  fallback_method: "email"               # Резервный метод
  email_recipients: ["user@corp-domain.ru"]
  chatbot_channel: "ai-assistant"
  
# Analysis Configuration
analysis:
  focus_areas:                          # Области анализа
    - "actions_required"                # Действия, требующие внимания
    - "deadlines"                       # Дедлайны и сроки
    - "suggestions"                     # Предложения
    - "sentiment"                       # Анализ тональности
  priority_keywords:                    # Ключевые слова для приоритета
    - "срочно"
    - "важно"
    - "дедлайн"
    - "проверить"
    - "подтвердить"
  ignore_patterns:                      # Паттерны для игнорирования
    - "^Re:"                          # Re: письма (повторы)
    - "automated notification"          # Автоматические уведомления
    - "no-reply@"                     # Автоматические рассылки
  
# Logging Configuration
logging:
  level: "info"                         # debug, info, warn, error
  file: "./logs/bot.log"
  max_size_mb: 50                       # Максимальный размер лога
  rotation_days: 7                      # Ротация логов

# Security Configuration
security:
  token_encryption: "aes-256-gcm"       # Шифрование токенов
  password_rotation_days: 90            # Частота смены паролей
  max_failed_attempts: 5               # Максимум неудачных попыток
  lockout_minutes: 30                   # Время блокировки
  
# Database Configuration (SQLite для кеша)
database:
  type: "sqlite"                        # SQLite для одиночного пользователя
  path: "./data/bot.db"
  timeout: 30                           # Таймаут подключения
  
# System settings
system:
  timezone: "Europe/Moscow"             # Часовой пояс
  work_hours:                           # Рабочие часы (для приоритизации)
    start: "09:00"
    end: "18:00"
  weekend_days: ["saturday", "sunday"]  # Выходные дни
```

### secure-config.yaml — Конфигурация безопасности (НЕ в репозитории!)

```yaml
# ЭТОТ ФАЙЛ ДОЛЖЕН БЫТЬ В .gitignore
secrets:
  imap_password: ""       # Заполняется через environment variables или secrets manager
  smtp_password: ""
  claude_api_key: ""
  express_bot_token: ""

encryption:
  method: "aes-256-gcm"
  key_source: "environment_variable"  # Или "secrets_manager", "hashicorp_vault"
```

## 4. Безопасность

### Методы защиты данных

#### Аутентификация и хранение секретов

```yaml
# Приоритеты получения секретов (по убыванию приоритета):
# 1. Environment variables (высший приоритет)
# 2. HashiCorp Vault (если доступен в корпоративной среде)
# 3. OS keychain (мак/линукс)
# 4. Зашифрованный файл secure-config.yaml (нижний приоритет)

# Пример использования:
IMAP_PASSWORD="your_secure_password"  # Set in environment
CLAUDE_API_KEY="sk-ant-..."           # Set in environment
EXPRESS_BOT_TOKEN="token_xxx"         # Set in environment
```

#### Шифрование токенов

```python
from cryptography.fernet import Fernet
import os

class SecureStorage:
    def __init__(self):
        # Ключ шифрования из environment variable
        self.encryption_key = os.environ.get('BOT_ENCRYPTION_KEY')
        if not self.encryption_key:
            raise EnvironmentError("BOT_ENCRYPTION_KEY не установлен")
        
        self.cipher = Fernet(self.encryption_key.encode())
    
    def encrypt_value(self, value):
        """Шифрование значения"""
        return self.cipher.encrypt(value.encode()).decode()
    
    def decrypt_value(self, encrypted_value):
        """Дешифрование значения"""
        return self.cipher.decrypt(encrypted_value.encode()).decode()
    
    def get_secret(self, key):
        """Получение секрета из безопасного хранилища"""
        # Сначала пробуем environment variable
        env_var = os.environ.get(key)
        if env_var:
            return env_var
        
        # Потом пробуем зашифрованный файл
        try:
            encrypted = self._read_encrypted_file(key)
            return self.decrypt_value(encrypted)
        except FileNotFoundError:
            raise KeyError(f"Секрет {key} не найден")
    
    def _read_encrypted_file(self, key):
        """Чтение зашифрованного значения из файла"""
        with open('./data/encrypted_secrets.db', 'r') as f:
            secrets = json.load(f)
        return secrets.get(key)
```

#### Модель угроз и защиты

| Угроза | Митигация |
|--------|-----------|
| Перехват IMAP пароля | SSL/TLS шифрование соединения |
| Утечка API ключа | Хранение только в environment variables |
| Несанкционированный доступ к письмам | Аутентификация IMAP + firewall rules |
| Отравление кеша | Валидация данных при записи/чтении |
| XSS через email контент | Санитизация HTML при выводе |

#### Политика ротации паролей

- Частота смены: каждые 90 дней (конфигурируемо)
- Автоматическое уведомление за 14 дней до истечения
- Резервные секреты хранятся с ограниченным доступом

## 5. Диаграмма компонентов

### Общая архитектура

```mermaid
graph TB
    subgraph "External Services"
        IMAP["IMAP Server<br/>imap.corporate-domain.ru:993"]
        SMTP["SMTP Server<br/>smtp.corporate-domain.ru:465"]
        Claude["Claude API<br/>claude.ai/api"]
        ExpressBot["Express Bot API<br/>express-bot.corp/webhook"]
    end
    
    subgraph "Email Intelligence Bot"
        subgraph "Core Services"
            Polling[Polling Service]
            Parser[Email Parser]
            Analyzer[NLP Analyzer]
            Formatter[Output Formatter]
            Scheduler[Task Scheduler]
        end
        
        subgraph "Data Layer"
            Cache[(SQLite Cache)]
            DB[(Bot Database)]
            Secrets[Secure Storage]
        end
        
        subgraph "Delivery Layer"
            ChatDelivery[Chat Delivery]
            EmailDelivery[Email Delivery]
        end
    end
    
    subgraph "Security"
        Encryption[Encryption Module]
        Auth[Auth Manager]
    end
    
    %% Data flows
    Polling -->|IMAP connection| IMAP
    Parser -->|Raw email data| Analyzer
    Analyzer -->|Analysis results| Cache
    Analyzer -->|Claude API request| Claude
    Formatter -->|Formatted output| ChatDelivery
    Formatter -->|Formatted output| EmailDelivery
    ChatDelivery -->|Webhook request| ExpressBot
    EmailDelivery -->|SMTP send| SMTP
    
    %% Control flows
    Scheduler -->|Trigger poll| Polling
    Scheduler -->|Trigger analysis| Analyzer
    Scheduler -->|Trigger delivery| Formatter
    
    %% Security flows
    Polling -.->|Auth| Secrets
    Parser -.->|Auth| Secrets
    Analyzer -.->|API key| Secrets
    Encryption -.->|Encrypt/Decrypt| Secrets
    
    %% Internal data flows
    Polling -->|Unseen emails| Parser
    Parser -->|Parsed emails| Analyzer
    Analyzer -->|Recommendations| Formatter
    Formatter -->|Delivery requests| ChatDelivery
    Formatter -->|Delivery requests| EmailDelivery
```

### Последовательность обработки письма

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant P as Polling Service
    participant IMAP as IMAP Server
    participant Parser as Email Parser
    participant Cache as SQLite Cache
    participant Analyzer as NLP Analyzer
    participant Claude as Claude API
    participant Formatter as Output Formatter
    participant Delivery as Delivery Service
    
    S->>P: Poll trigger (every 5 min)
    P->>IMAP: Connect (SSL) + Auth
    IMAP-->>P: Connection established
    P->>IMAP: SELECT INBOX + SEARCH UNSEEN
    IMAP-->>P: Email IDs list
    P->>IMAP: FETCH RFC822 (for each email)
    IMAP-->>P: Raw email data
    
    loop For each new email
        P->>Parser: Parse MIME content
        Parser->>Cache: Check if seen before
        Cache-->>Parser: Not found (new email)
        
        Parser->>Analyzer: Extract text + metadata
        Analyzer->>Claude: Send analysis request
        Claude-->>Analyzer: Analysis results
        Analyzer->>Cache: Store analysis cache
        Analyzer->>Formatter: Generate recommendations
        
        Formatter->>Delivery: Deliver recommendations
        alt ChatBot delivery
            Delivery->>ExpressBot: Webhook request
            ExpressBot-->>Delivery: Acknowledged
        else Email delivery
            Delivery->>SMTP: Send email
            SMTP-->>Delivery: Delivered
        end
        
        P->>IMAP: Mark as \\Seen + STORE flags
    end
    
    IMAP-->>P: Completion confirmation
```

### Структура директорий проекта

```
email-intelligence-bot/
├── main.py                    # Точка входа
├── config/
│   ├── main.yaml              # Основная конфигурация
│   └── secure-config.yaml     # Секреты (gitignored)
├── core/
│   ├── polling_service.py     # IMAP polling
│   ├── email_parser.py        # MIME parsing
│   ├── nlp_analyzer.py        # Claude API integration
│   ├── output_formatter.py    # Recommendation formatting
│   └── task_scheduler.py      # Async scheduling
├── delivery/
│   ├── chatbot_delivery.py    # Express Bot webhook
│   └── email_delivery.py      # SMTP delivery
├── data/
│   ├── cache.db               # SQLite cache (created at runtime)
│   ├── bot.db                 # SQLite database (created at runtime)
│   └── encrypted_secrets.db   # Encrypted secrets (created at runtime)
├── logs/                      # Логи (created at runtime)
├── tests/
│   ├── test_polling.py
│   ├── test_parser.py
│   ├── test_analyzer.py
│   └── test_delivery.py
├── requirements.txt           # Python dependencies
├── .gitignore
└── README.md
```

### Зависимости (requirements.txt)

```txt
aioimaplib==1.1        # Async IMAP client
aiosmtplib==3.0.2      # Async SMTP client
python-dotenv==1.0.1   # Environment variables management
pyyaml==6.0.2          # YAML configuration
cryptography==43.0.1   # Encryption for secrets
sqlite-utils==3.36     # SQLite database operations
anthropic==0.45.0      # Claude API client
express-bot-sdk==2.1.0 # Express Bot webhook integration
asyncio-mqtt==0.16.1   # Async MQTT for real-time updates (optional)
loguru==0.7.3          # Enhanced logging
```

---

## Примечания к реализации

1. **Масштабирование**: Для одного пользователя — SQLite достаточно. Для многопользовательского режима заменить на PostgreSQL.
2. **Очередь задач**: При большом количестве писем использовать Redis или Celery.
3. **Мониторинг**: Добавить healthcheck эндпоинты для отслеживания состояния сервиса.
4. **Логирование**: Подробное логирование всех операций для отладки и аудита.
5. **Обработка ошибок**: Graceful degradation при недоступности Claude API или IMAP сервера.
