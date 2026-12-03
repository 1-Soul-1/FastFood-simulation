import asyncio

async def receive_messages(reader):
    try:
        while True:
            data = await reader.readline()
            if not data:
                print("\nСервер закрыл соединение.")
                break
            print(f"\nОтвет: {data.decode('utf-8').strip()}")
            print("Ваш заказ: ", end="", flush=True)
    except (ConnectionError, asyncio.CancelledError):
        pass

async def main():
    reader, writer = await asyncio.open_connection("127.0.0.1", 8888)
    print("Меню: бургер, картошка, кола, наггетсы")
    print("Формат заказа -> Имя: блюдо1 блюдо2 (или 'exit' для выхода)\n")

    receive_task = asyncio.create_task(receive_messages(reader))

    try:
        while True:
            message = await asyncio.to_thread(input, "Ваш заказ: ")

            if message.strip().lower() == "exit":
                break
            if not message.strip():
                continue

            writer.write((message + "\n").encode("utf-8"))
            await writer.drain()
    except Exception as e:
        print(f"Ошибка: {e}")
    finally:
        receive_task.cancel()
        writer.close()
        await writer.wait_closed()

if __name__ == "__main__":
    asyncio.run(main())
    

# Реализовать:
# приоритет заказов, если получится

# Реализовать:
# графический интерфейс блока с товарами на react и чтобы только зарегистрированный пользователь мог сделать заказ.
# Отдельная таблица где будут храниться выполненые заказы.
# Сделать свои товары, где у продуктов есть таймер выполнения и сделать проверку на вылезания за таймер.
# Реализовать систему заказа товаров, как в ресторанах/фастфуде.