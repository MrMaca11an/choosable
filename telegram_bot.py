import os
import asyncio
from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

dp = Dispatcher()
@dp.message(CommandStart())
async def start(message: Message):
    await message.answer('Что хочется сегодня? Выберем вместе.', reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text='Подобрать блюдо', web_app=WebAppInfo(url=os.environ['PUBLIC_APP_URL']))]]))

async def main():
    await dp.start_polling(Bot(os.environ['TELEGRAM_BOT_TOKEN']))
if __name__ == '__main__':
    asyncio.run(main())
