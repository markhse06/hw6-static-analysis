import secrets
from typing import Literal, Optional

from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    def __init__(self, login: str) -> None:
        self.storage: Optional[IAccountDataSource] = None
        self.login = login
        self._private_key: list[str] = [""] * 256
        self.active_session: Optional[int] = None

        for index in range(len(self._private_key)):
            self._private_key[index] = secrets.token_hex(32)

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> Optional[int]:
        return self.active_session

    def withdraw(self, amount: float) -> OperationResponse:
        response = self._fetch_response("withdraw", amount)
        return self._normalise_response(response, allow_no_money=True)

    def deposit(self, amount: float) -> OperationResponse:
        response = self._fetch_response("deposit", amount)
        return self._normalise_response(response)

    def get_balance(self) -> OperationResponse:
        response = self._fetch_response("get_balance")
        return self._normalise_response(response)

    def _fetch_response(
        self,
        operation: Literal["withdraw", "deposit", "get_balance"],
        amount: Optional[float] = None,
    ) -> OperationResponse:
        if self.storage is None:
            return OperationResponse(OperationResponse.CONNECTION_ERROR)
        if self.active_session is None:
            return OperationResponse(OperationResponse.NOT_LOGGED)
        if operation == "get_balance":
            return self.storage.get_balance(self.login, self.active_session)
        if operation == "withdraw":
            return self.storage.withdraw(self.login, self.active_session, amount or 0.0)
        return self.storage.deposit(self.login, self.active_session, amount or 0.0)

    @staticmethod
    def _normalise_response(
        response: OperationResponse, allow_no_money: bool = False
    ) -> OperationResponse:
        error_responses = {
            OperationResponse.CONNECTION_ERROR: OperationResponse.CONNECTION_ERROR,
            OperationResponse.INCORRECT_SESSION: OperationResponse.INCORRECT_SESSION,
            OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED,
        }
        if response.code in error_responses:
            return OperationResponse(error_responses[response.code])
        if response.code == OperationResponse.UNDEFINED_ERROR:
            return response
        success_codes = {OperationResponse.SUCCEED}
        if allow_no_money:
            success_codes.add(OperationResponse.NO_MONEY)
        if response.code in success_codes and isinstance(response.body, float):
            return OperationResponse(response.code, response.body)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def init_data_storage(self, accounts_data: IAccountDataSource) -> None:
        self.storage = accounts_data
