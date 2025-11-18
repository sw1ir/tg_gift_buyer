from telethon import TelegramClient, functions, types, errors, events
from telethon.sessions import StringSession
import asyncio
import telethon
import platform
import os

# Загрузка конфиденциальных данных
app_id = 
app_hash = ""
phone = ""
YOUR_USER_ID = 
debil_user_id = 
debil1 = "@"
RECIPIENTS = []

# Глобальная переменная для баланса
current_balance = 0


async def send_gift(client, gift, recipient):
    """Отправляет один подарок одному получателю"""
    global current_balance

    try:
        input_invoice = types.InputInvoiceStarGift(
            hide_name=True,
            peer=await client.get_input_entity(recipient),
            gift_id=gift.id,
            message=types.TextWithEntities(text="", entities=[])
        )

        payment_form = await client(
            functions.payments.GetPaymentFormRequest(invoice=input_invoice)
        )

        await client(
            functions.payments.SendStarsFormRequest(
                form_id=payment_form.form_id,
                invoice=input_invoice)
        )

        # Обновляем баланс
        current_balance -= gift.stars
        print(f"✅ Отправлен подарок {gift.stars}★ для {recipient} | Остаток: {current_balance}★")
        return True

    except errors.BadRequestError as e:
        if 'BALANCE_TOO_LOW' in str(e):
            print("⚠️ Недостаточно звезд!")
            return False
        elif 'GIFT_SLUG_INVALID' in str(e) or 'GIFT_INVALID' in str(e):
            print(f"🚫 Подарок {gift.id} недоступен!")
            return False
        print(f"🚫 Ошибка: {str(e)[:50]}")
        return False
    except Exception as e:
        print(f"⚠️ Неизвестная ошибка: {str(e)[:50]}")
        return False


async def process_gift(client, gift):
    """Обрабатывает один подарок, отправляя максимально возможное количество"""
    global current_balance
    total_sent = 0

    # Пока хватает баланса на этот подарок
    while current_balance >= gift.stars:
        # Для каждого получателя
        for recipient in RECIPIENTS:
            if current_balance < gift.stars:
                break

            # Отправляем подарок
            success = await send_gift(client, gift, recipient)
            if not success:
                break

            total_sent += 1
            await asyncio.sleep(2)  # Пауза между отправками

        # Если не удалось отправить ни одного подарка в этом цикле
        if total_sent == 0:
            break

    return total_sent


async def main():
    global current_balance

    # Создаем клиент Telegram
    client = TelegramClient(
        StringSession(),
        app_id,
        app_hash,
        system_version=platform.uname().release,
        device_model=platform.uname().machine,
        app_version=telethon.version.__version__
    )

    await client.start(phone)

    # Проверяем авторизацию
    if not await client.is_user_authorized():
        print("❌ Ошибка авторизации!")
        return

    print("🤖 Бот запущен. Ожидаем новые подарки...")
    print("⚠️ Для установки баланса отправьте боту сообщение: stars <количество>")

    # Обработчик сообщений
    @client.on(events.NewMessage)
    async def handler(event):
        global current_balance

        if event.sender_id == YOUR_USER_ID or event.sender_id == debil_user_id:
            text = event.message.message.strip().lower()

            if text.startswith('stars'):
                try:
                    parts = text.split()
                    if len(parts) > 1:
                        current_balance = int(parts[1])
                        print(f"✅ Баланс обновлен: {current_balance} звезд")
                        await event.reply(f"⭐ Баланс: {current_balance} звезд")
                except ValueError:
                    await event.reply("⚠️ Ошибка формата")
            elif text.startswith('status'):
                await event.reply(f"Работаю")

    # Фоновая задача для обработки сообщений
    client.loop.create_task(client.run_until_disconnected())

    # Основной цикл
    while True:
        try:
            # Проверка новых подарков
            star_gifts = await client(
                functions.payments.GetStarGiftsRequest(hash=0))

            # Фильтруем доступные подарки
            available_gifts = [
                g for g in star_gifts.gifts
                if not g.sold_out and g.limited
            ]

            if not available_gifts:
                await asyncio.sleep(2)
                continue

            # Сортируем по убыванию стоимости
            available_gifts.sort(key=lambda x: x.stars, reverse=True)
            print(f"🎁 Найдено подарков: {len(available_gifts)} | Самый дорогой: {available_gifts[0].stars}★")

            # Обрабатываем каждый подарок, начиная с самого дорогого
            for gift in available_gifts:
                # Если баланса недостаточно даже для одного подарка
                if current_balance < gift.stars:
                    print(f"⏩ Пропускаем {gift.stars}★ (недостаточно баланса)")
                    continue

                print(f"\n🆕 Обработка подарка {gift.stars}★")
                sent_count = await process_gift(client, gift)

                if sent_count > 0:
                    print(f"✓ Отправлено {sent_count} подарков по {gift.stars}★")

            await asyncio.sleep(2)

        except Exception as e:
            print(f"🔥 Критическая ошибка: {str(e)[:100]}")
            await asyncio.sleep(2)


if __name__ == '__main__':
    asyncio.run(main())
