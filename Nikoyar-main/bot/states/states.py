from aiogram.fsm.state import State, StatesGroup


class SearchState(StatesGroup):
    waiting_query = State()


class RequestState(StatesGroup):
    waiting_name = State()
    waiting_phone = State()


class BroadcastState(StatesGroup):
    waiting_text = State()
    waiting_photo = State()
    confirm = State()


class AddProductState(StatesGroup):
    name = State()
    category = State()
    description = State()
    specs = State()
    price = State()
    photo = State()


class EditPriceState(StatesGroup):
    waiting_price = State()


class AddPromoState(StatesGroup):
    title = State()
    description = State()
    dates = State()
