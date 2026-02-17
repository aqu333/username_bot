import asyncio
import logging
from datetime import datetime
from telethon import TelegramClient, events
from telethon.tl import functions
from telethon.errors import FloodWaitError
import configparser

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class UsernameHunter:
    def __init__(self, api_id, api_hash, phone):
        self.api_id = int(api_id)
        self.api_hash = api_hash
        self.phone = phone
        self.client = TelegramClient('username_hunter', self.api_id, self.api_hash)
        self.channel = None
        self.is_monitoring = False
        
    async def start(self):
        """Запуск клиента"""
        await self.client.start(phone=self.phone)
        logger.info("✅ Клиент успешно запущен")
        
        # Проверяем наличие канала @dashaidiotka67
        await self.check_channel()
        
    async def check_channel(self):
        """Проверка наличия канала @dashaidiotka67 для установки username"""
        try:
            dialogs = await self.client.get_dialogs()
            channels = [d for d in dialogs if d.is_channel]
            
            if not channels:
                logger.error("❌ У вас нет каналов! Сначала создайте канал.")
                return False
            
            # Ищем канал @dashaidiotka67
            target_username = "dashaidiotka67"  # Ваш новый канал
            found_channel = None
            
            for dialog in channels:
                entity = dialog.entity
                if hasattr(entity, 'username') and entity.username == target_username:
                    found_channel = entity
                    logger.info(f"✅ Найден ваш канал: {entity.title} (@{entity.username})")
                    break
            
            if found_channel:
                self.channel = found_channel
                logger.info(f"✅ Использую канал: {self.channel.title} (@{self.channel.username})")
                return True
            else:
                logger.error(f"❌ Канал @{target_username} не найден!")
                logger.info("Доступные каналы:")
                for dialog in channels:
                    entity = dialog.entity
                    username = getattr(entity, 'username', 'без username')
                    logger.info(f"  - {entity.title} (@{username})")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка при проверке канала: {e}")
            return False
    
    async def set_username(self, username):
        """Попытка установить username для канала"""
        try:
            # Проверяем, не установлен ли уже этот username
            if hasattr(self.channel, 'username') and self.channel.username == username:
                logger.info(f"ℹ️ Username @{username} уже установлен на этот канал")
                return True
                
            logger.info(f"🎯 Пытаюсь установить @{username} для канала @{self.channel.username}...")
            
            result = await self.client(functions.channels.UpdateUsernameRequest(
                channel=self.channel,
                username=username
            ))
            
            logger.info(f"✅ Username @{username} УСПЕШНО УСТАНОВЛЕН!")
            
            # Обновляем информацию о канале
            self.channel = await self.client.get_entity(self.channel.id)
            return True
            
        except FloodWaitError as e:
            wait_time = e.seconds
            logger.warning(f"⚠️ Flood wait: нужно подождать {wait_time} секунд")
            await asyncio.sleep(wait_time)
            return False
            
        except Exception as e:
            error_text = str(e)
            if "USERNAME_NOT_MODIFIED" in error_text:
                logger.info(f"ℹ️ Username @{username} уже установлен")
                return True
            elif "USERNAME_INVALID" in error_text:
                logger.error(f"❌ Недопустимый username: {username}")
            elif "USERNAME_OCCUPIED" in error_text:
                logger.warning(f"⚠️ @{username} только что заняли другой попыткой...")
            else:
                logger.error(f"❌ Ошибка при установке @{username}: {e}")
            return False
    
    async def check_username_availability(self, username):
        """Проверка доступности username"""
        try:
            # Этот метод возвращает True если username доступен
            result = await self.client(functions.account.CheckUsernameRequest(
                username=username
            ))
            
            # Если result = True - username свободен!
            if result:
                logger.info(f"✅ @{username} СВОБОДЕН!")
                return True
            else:
                logger.info(f"❌ @{username} занят")
                return False
                
        except FloodWaitError as e:
            logger.warning(f"⚠️ Flood wait при проверке: {e.seconds}с")
            await asyncio.sleep(e.seconds)
            return False
            
        except Exception as e:
            error_text = str(e)
            # В некоторых версиях API свободный username вызывает исключение
            if "USERNAME_NOT_OCCUPIED" in error_text or "Username not occupied" in error_text or "Nobody is using this username" in error_text:
                logger.info(f"✅ @{username} СВОБОДЕН (подтверждено API)!")
                return True
            else:
                logger.error(f"Ошибка при проверке @{username}: {e}")
                return False
    
    async def monitor_username(self, target_username, check_interval=60):
        """Мониторинг и автоматическое занятие username"""
        logger.info(f"🔍 Начинаю мониторинг @{target_username} (интервал: {check_interval}с)")
        
        self.is_monitoring = True
        attempts = 0
        start_time = datetime.now()
        
        while self.is_monitoring:
            try:
                attempts += 1
                current_time = datetime.now().strftime('%H:%M:%S')
                logger.info(f"📊 Проверка #{attempts} для @{target_username} в {current_time}")
                
                is_available = await self.check_username_availability(target_username)
                
                if is_available:
                    logger.info(f"🎯 @{target_username} СТАЛ ДОСТУПЕН! Пытаюсь занять...")
                    success = await self.set_username(target_username)
                    
                    if success:
                        elapsed = datetime.now() - start_time
                        logger.info(f"✅ УСПЕХ! Username @{target_username} теперь установлен на канал @dashaidiotka67!")
                        
                        # Отправляем уведомление себе
                        try:
                            await self.client.send_message(
                                'me',
                                f"🎉 **Username УСПЕШНО ЗАНЯТ!**\n\n"
                                f"📝 **@{target_username}**\n"
                                f"📅 Дата: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                                f"📊 Проверок: {attempts}\n"
                                f"⏱ Время ожидания: {elapsed}\n"
                                f"📢 Канал: {self.channel.title} (@dashaidiotka67)\n\n"
                                f"🔗 Ссылка: https://t.me/{target_username}"
                            )
                        except Exception as e:
                            logger.error(f"Не удалось отправить уведомление: {e}")
                        
                        self.is_monitoring = False
                        return True
                    else:
                        logger.warning(f"❌ Не удалось занять @{target_username}, пробуем снова через {check_interval}с...")
                else:
                    logger.info(f"⏳ @{target_username} пока занят, следующая проверка через {check_interval}с")
                        
            except Exception as e:
                logger.error(f"Ошибка в цикле мониторинга: {e}")
                
            # Ждем перед следующей проверкой
            await asyncio.sleep(check_interval)
        
        return False

class BotController:
    def __init__(self, hunter):
        self.hunter = hunter
        self.running_tasks = {}
        self.check_intervals = {}
        
    async def setup_handlers(self):
        """Настройка обработчиков команд"""
        
        @self.hunter.client.on(events.NewMessage(pattern=r'/start'))
        async def start_handler(event):
            await event.reply(
                "🤖 **Бот для мониторинга username**\n\n"
                "**Команды:**\n"
                "/check username - проверить доступность\n"
                "/monitor username [интервал] - начать мониторинг\n"
                "/stop username - остановить мониторинг\n"
                "/list - показать активные мониторинги\n"
                "/channel - информация о канале\n"
                "/x00dex - статус мониторинга @x00dex\n"
                "/status - общий статус бота"
            )
            
        @self.hunter.client.on(events.NewMessage(pattern=r'/status'))
        async def status_handler(event):
            if self.hunter.channel:
                channel_username = self.hunter.channel.username or "не установлен"
                monitoring_status = "АКТИВЕН" if 'x00dex' in self.running_tasks and not self.running_tasks['x00dex'].done() else "НЕ АКТИВЕН"
                
                await event.reply(
                    f"📊 **Общий статус бота**\n\n"
                    f"🤖 Бот: **АКТИВЕН**\n"
                    f"📢 Канал: @{channel_username}\n"
                    f"🎯 Цель: @x00dex\n"
                    f"🔍 Мониторинг: {monitoring_status}\n"
                    f"⏱ Интервал: 60 секунд\n\n"
                    f"🔗 https://t.me/x00dex"
                )
            else:
                await event.reply("❌ Бот не настроен: канал не найден")
            
        @self.hunter.client.on(events.NewMessage(pattern=r'/check(?:@\w+)?\s+(.+)'))
        async def check_handler(event):
            username = event.pattern_match.group(1).strip('@')
            await event.reply(f"🔍 Проверяю @{username}...")
            
            is_available = await self.hunter.check_username_availability(username)
            
            if is_available:
                await event.reply(f"✅ @{username} доступен!")
            else:
                await event.reply(f"❌ @{username} занят")
                
        @self.hunter.client.on(events.NewMessage(pattern=r'/monitor(?:@\w+)?\s+(.+?)(?:\s+(\d+))?$'))
        async def monitor_handler(event):
            match = event.pattern_match
            username = match.group(1).strip('@')
            interval = int(match.group(2)) if match.group(2) else 60
            
            if username in self.running_tasks and not self.running_tasks[username].done():
                await event.reply(f"⚠️ @{username} уже в мониторинге")
                return
                
            await event.reply(f"🔍 Начинаю мониторинг @{username} с интервалом {interval}с")
            
            task = asyncio.create_task(
                self.hunter.monitor_username(username, interval)
            )
            self.running_tasks[username] = task
            self.check_intervals[username] = interval
            
            task.add_done_callback(
                lambda t, u=username: self.task_completed(u, t)
            )
            
        @self.hunter.client.on(events.NewMessage(pattern=r'/stop(?:@\w+)?\s+(.+)'))
        async def stop_handler(event):
            username = event.pattern_match.group(1).strip('@')
            
            if username in self.running_tasks and not self.running_tasks[username].done():
                self.running_tasks[username].cancel()
                self.hunter.is_monitoring = False
                await asyncio.sleep(1)
                await event.reply(f"⏹ Остановлен мониторинг @{username}")
            else:
                await event.reply(f"❌ @{username} не отслеживается")
                
        @self.hunter.client.on(events.NewMessage(pattern=r'/list'))
        async def list_handler(event):
            active = []
            for username, task in self.running_tasks.items():
                if not task.done():
                    interval = self.check_intervals.get(username, 60)
                    active.append(f"• @{username} (интервал: {interval}с)")
            
            if active:
                await event.reply(
                    f"**Активные мониторинги:**\n" + "\n".join(active)
                )
            else:
                await event.reply("Нет активных мониторингов")
                
        @self.hunter.client.on(events.NewMessage(pattern=r'/channel'))
        async def channel_handler(event):
            if self.hunter.channel:
                username = getattr(self.hunter.channel, 'username', 'отсутствует')
                await event.reply(
                    f"**Информация о канале:**\n"
                    f"📢 Название: {self.hunter.channel.title}\n"
                    f"🔗 Username: @{username if username else 'не установлен'}\n"
                    f"🆔 ID: {self.hunter.channel.id}"
                )
            else:
                await event.reply("❌ Канал не найден")
                
        @self.hunter.client.on(events.NewMessage(pattern=r'/x00dex'))
        async def x00dex_handler(event):
            if 'x00dex' in self.running_tasks and not self.running_tasks['x00dex'].done():
                interval = self.check_intervals.get('x00dex', 60)
                channel_username = self.hunter.channel.username if self.hunter.channel else 'не найден'
                await event.reply(
                    f"🔍 **Статус мониторинга @x00dex**\n\n"
                    f"📊 Статус: **АКТИВЕН**\n"
                    f"⏱ Интервал: {interval}с\n"
                    f"📢 Канал: @{channel_username}\n"
                    f"🎯 Цель: https://t.me/x00dex"
                )
            else:
                await event.reply("❌ Мониторинг @x00dex не активен")
                
    def task_completed(self, username, task):
        """Callback при завершении задачи мониторинга"""
        try:
            if task.exception():
                logger.error(f"Задача {username} завершилась с ошибкой: {task.exception()}")
            elif task.cancelled():
                logger.info(f"Задача {username} отменена")
            else:
                logger.info(f"✅ Задача {username} успешно завершена - username занят!")
        except:
            pass
        
        if username in self.running_tasks:
            del self.running_tasks[username]
        if username in self.check_intervals:
            del self.check_intervals[username]

async def main():
    # Загружаем конфигурацию
    config = configparser.ConfigParser()
    config.read('config.ini')
    
    api_id = config['Telegram']['api_id']
    api_hash = config['Telegram']['api_hash']
    phone = config['Telegram']['phone']
    
    # Создаем охотника за username
    hunter = UsernameHunter(api_id, api_hash, phone)
    await hunter.start()
    
    # Создаем и настраиваем контроллер
    controller = BotController(hunter)
    await controller.setup_handlers()
    
    logger.info("🤖 Бот запущен и готов к работе!")
    logger.info("=" * 60)
    logger.info("🎯 ЦЕЛЬ: @x00dex")
    logger.info("📢 КАНАЛ: @dashaidiotka67")
    logger.info("⏱ ИНТЕРВАЛ: 60 секунд")
    logger.info("=" * 60)
    
    # АВТОМАТИЧЕСКИЙ МОНИТОРИНГ @x00dex С ИНТЕРВАЛОМ 60 СЕКУНД
    check_interval = 60
    
    # Запускаем мониторинг
    task = asyncio.create_task(hunter.monitor_username("x00dex", check_interval))
    controller.running_tasks["x00dex"] = task
    controller.check_intervals["x00dex"] = check_interval
    
    logger.info(f"🔍 АВТОМАТИЧЕСКИ ЗАПУЩЕН МОНИТОРИНГ @x00dex")
    logger.info(f"⏱ Интервал проверки: {check_interval} секунд")
    logger.info(f"📢 Username будет установлен на канал @dashaidiotka67")
    logger.info("=" * 60)
    logger.info("📝 Команды управления доступны в Telegram")
    logger.info("   /start - список всех команд")
    logger.info("   /status - общий статус")
    logger.info("   /x00dex - статус мониторинга")
    logger.info("=" * 60)
    
    # Держим бота запущенным
    await hunter.client.run_until_disconnected()

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
