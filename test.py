from ollama import Client


client = Client(host="http://localhost:11435")
IS_THINK = True

stream = client.chat(
    model='qwen3-vl:4b',
    messages=[
        {
            'role': 'user',
            'content': """                
                    Задача:
                    -------
                    На вход ты получаешь фотографию чека из магазина и JSON (извлеченный данные из текста полученного через OCR по этому чеку).
                    Сравни этот JSON с фотографией и поробуй найти неточности или подтверди что данные в JSON верные.
                    Нужно проверить ТОЛЬКО информацию о списке покупок.


                    Пимечания:
                    ----------
                    * В JSON ниже могут быть ошибки. Если ты заметишь их в итоговом ответе добавь к объекту поле verdict и напиши в него найденные разногласия или предложения по улучшению написания наименования или стоимости или чего либо ещё.
                    * В некоторых чеках информация о товаре разбита на несколько строк, поэтому в JSON который будет указан ниже могут быть ошибки с связанные с этим и вместо наименования может быть указана информация о цене и т.д. то гда надо найти исходную строку с наименованием и в verdict добавить это наблюдение.
                    * В чеке чаще всего скидка не укаывается в процентах, поэтому если ты встретишь на картинке символ % или надпись типа "НДС", "НАС", "НС", а чавсего и то и то рядом, то это скорее всего НДС и просто игнорируй этот кусочек информации об НДС.
                    * Так же проверь по возможности корректность заполнения полей quantity, unit, price_per_unit, total_price



                    Текст JSON:
                    -----------
                    ```json
                    { "items": [ { "name": "HAC 10%", "quantity": 1, "unit": "шт", "price_per_unit": 71.99, "total_price": 71.99, "raw_line": "HAC 10% 71.99 71.99* 1шт 71.99" }, { "name": "Масло Злато подсолн.рафин.", "quantity": 1, "unit": "1", "price_per_unit": 139.99, "total_price": 139.99, "raw_line": "HAC 10% 156.79 16.80 139.99* 1WT 139.99" }, { "name": "ЧЕРК.Пр/МЯС.КОРОЙК. ФЕРМ.В/К1КГ", "quantity": 0.352, "unit": null, "price_per_unit": null, "total_price": 281.6, "raw_line": "HAC 10% 799.99 799.99* 0.352Kr 281.60" }, { "name": "6583 УльянкА Масло сл/сл.82.5% 160г [M+]", "quantity": 1, "unit": "ш", "price_per_unit": 229.99, "total_price": 229.99, "raw_line": "HAC 10% 229.99 229.99* 1шT 229.99" }, { "name": "Ветчина из инд.6/с400г", "quantity": 1, "unit": "шт", "price_per_unit": 159.99, "total_price": 159.99, "raw_line": "HAC 10% 159.99 159.99* 1шт 159.99" }, { "name": "RAP.Бум.ДЕLUЖЕ ТУал.6ел.4сл.4р.", "quantity": 1, "unit": "1", "price_per_unit": 229.99, "total_price": 229.99, "raw_line": "HAC 20% 229.99 229.99* 1WT 229.99" } ] }
                    ```


                    Долго не рассуждай и дай ответ коротко и по делу.
            """,
            'images': ['./1.jpeg']
        }
    ],
    think=IS_THINK,
    stream=True
)
if IS_THINK:
    print("[Думаю...]: ", end="", flush=True)
thinking_done = False

for chunk in stream:
    if hasattr(chunk.message, 'thinking') and chunk.message.thinking:
        print(chunk.message.thinking, end="", flush=True)

    elif chunk.message.content:
        if not thinking_done:
            print('\n\n[Ответ]: ', end="", flush=True)
            thinking_done = True
        print(chunk["message"]["content"], end="", flush=True)

print()