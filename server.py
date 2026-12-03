from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from orders_api import bp as orders_bp, init_orders_db, start_background_cooks

import asyncio
import random

app = Flask(__name__)
CORS(app)

app.register_blueprint(orders_bp)
init_orders_db()
start_background_cooks() 

HOST = "127.0.0.1"
PORT = 8888

# блюдо -> (время готовки, цена)
MENU = {"бургер": (3.0, 250), "картошка": (1.5, 120), "кола": (0.5, 90), "наггетсы": (2.0, 180)}

order_queue = asyncio.Queue()             # общая очередь блюд на кухню
kitchen_semaphore = asyncio.Semaphore(2)  # на кухне всего 2 плиты
cashier_lock = asyncio.Lock()             # блокировка для кассы

stats = {"orders": 0, "income": 0}

async def cook_worker(cook_id): # работает в фоне
    while True:
        order_num, customer, dish_name, cook_time, price, done_queue = await order_queue.get()

        async with kitchen_semaphore:
            print(f"[Повар #{cook_id}] Готовит '{dish_name}' для {customer} (Заказ #{order_num})...")
            await asyncio.sleep(cook_time)
            print(f"[Повар #{cook_id}] В заказе #{order_num} готово: '{dish_name}'!")
    
        await done_queue.put(price) # сообщаем фоновой задаче этого заказа, что блюдо готово
        order_queue.task_done()

async def wait_order_ready(order_num, customer, dishes, done_queue, writer, write_lock):
    try:
        total_price = 0
        for _ in range(len(dishes)):
            dish_price = await done_queue.get()
            total_price += dish_price

        async with cashier_lock: # фиксируем полностью выполненный заказ в кассе
            stats["orders"] += 1
            stats["income"] += total_price
            print(f"[КАССА] Выручка: {stats['income']} руб. | Заказов: {stats['orders']}")

        async with write_lock: # отправляем сообщение о готовности клиенту
            receipt = f"ГОТОВО! Заказ #{order_num} ({', '.join(dishes)}) для {customer}. К оплате: {total_price} руб.\n"
            writer.write(receipt.encode("utf-8"))
            await writer.drain()
    except ConnectionError:
        pass

async def handle_client(reader, writer):
    address = writer.get_extra_info("peername")
    print(f"[СЕТЬ] Подключился клиент: {address}")

    write_lock = asyncio.Lock()  # защита, чтобы чек и выдача не перемешались
    active_orders = []           # список фоновых задач ожидания заказов этого клиента

    try:
        while True:
            data = await reader.readline()
            if not data:
                break

            message = data.decode("utf-8").strip()
            if ":" not in message:
                async with write_lock:
                    writer.write("Ошибка! Пишите в формате Имя: блюдо1 блюдо2\n".encode("utf-8"))
                    await writer.drain()
                continue

            customer, raw_dishes = message.split(":", 1)
            customer = customer.strip()
            dishes = raw_dishes.strip().lower().split()

            if not dishes:
                async with write_lock:
                    writer.write("Ошибка! Вы не указали ни одного блюда.\n".encode("utf-8"))
                    await writer.drain()
                continue

            unknown_dishes = [d for d in dishes if d not in MENU]
            if unknown_dishes:
                async with write_lock:
                    writer.write(f"Ошибка! В меню нет: {', '.join(unknown_dishes)}\n".encode("utf-8"))
                    await writer.drain()
                continue

            order_num = random.randint(100, 999)
            print(f"[КАССА] Принят заказ #{order_num}: {customer} -> {', '.join(dishes)}")
            done_queue = asyncio.Queue()

            for dish_name in dishes: # кидаем все блюда на кухню
                cook_time, price = MENU[dish_name]
                await order_queue.put((order_num, customer, dish_name, cook_time, price, done_queue))

            task = asyncio.create_task( # запускаем ожидание готовности этого заказа В ФОНЕ
                wait_order_ready(order_num, customer, dishes, done_queue, writer, write_lock)
            )
            active_orders.append(task)

            async with write_lock: # сразу выдаем чек о принятии и возвращаемся в начало цикла к следующему заказу
                msg = f"ПРИНЯТ! Заказ #{order_num} ({', '.join(dishes)}) передан на кухню.\n"
                writer.write(msg.encode("utf-8"))
                await writer.drain()
    except ConnectionError:
        pass
    except Exception as e:
        print(f"[ОШИБКА] {address}: {e}")
    finally:
        for task in active_orders:
            task.cancel()
        writer.close()
        await writer.wait_closed()
        print(f"Клиент {address} отключился.")

async def main():
    cooks = [
        asyncio.create_task(cook_worker(1)),
        asyncio.create_task(cook_worker(2)),
    ]

    server = await asyncio.start_server(handle_client, HOST, PORT)
    print(f"Сервер запущен на {HOST}:{PORT}\n")

    try:
        async with server:
            await server.serve_forever()
    finally:
        for cook in cooks:
            cook.cancel()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
    
    
# Реализовать:
# приоритет заказов, если получится

# Реализовать:
# графический интерфейс блока с товарами на react и чтобы только зарегистрированный пользователь мог сделать заказ.
# Отдельная таблица где будут храниться выполненые заказы.
# Сделать свои товары, где у продуктов есть таймер выполнения и сделать проверку на вылезания за таймер.
# Реализовать систему заказа товаров, как в ресторанах/фастфуде.


