from collections import deque
from threading import Lock
from typing import Optional

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    def __init__(
        self,
        auth_source: IAuthorizationSource,
        accounts_data_source: IAccountDataSource,
    ) -> None:
        self.server_auth_data: Optional[IAuthorizationSource] = None
        self.server_accounts_data: Optional[IAccountDataSource] = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(auth_source, accounts_data_source)

    @staticmethod
    def get_encoded_password(password: str) -> str:
        return f"encoded_{password}"

    def init(
        self,
        auth_source: IAuthorizationSource,
        data_source: IAccountDataSource,
    ) -> None:
        if self.server_auth_data is not None or self.server_accounts_data is not None:
            raise OperationException(
                OperationResponse(code=OperationResponse.ALREADY_INITIATED)
            )
        if auth_source is None or data_source is None:
            raise OperationException(
                OperationResponse(code=OperationResponse.NULL_ARGUMENT)
            )
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str, password: str) -> Optional[Account]:
        return self._authenticate(login, password, is_registration=True)

    def login(self, login: str, password: str) -> Optional[Account]:
        return self._authenticate(login, password, is_registration=False)

    def _authenticate(
        self, login: str, password: str, is_registration: bool
    ) -> Optional[Account]:
        if self._reject_empty_credentials(login, password):
            return None

        with self.accounts_lock:
            if self._reject_active_account(login, is_registration):
                return None

            encoded_password = self.get_encoded_password(password)
            response = (
                self.call_register(login, encoded_password)
                if is_registration
                else self.call_login(login, encoded_password)
            )
            if response.code != OperationResponse.SUCCEED:
                self._record_authentication_failure(response, is_registration)
                return None

            return self._activate_account(login, response.body)

    def _reject_empty_credentials(self, login: str, password: str) -> bool:
        if not login or not password:
            self.register_exception(
                OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
            )
            return True
        return False

    def _reject_active_account(self, login: str, is_registration: bool) -> bool:
        active_account = self.active_accounts.get(login)
        if active_account is None:
            return False
        error_code = (
            OperationResponse.ALREADY_INITIATED
            if is_registration
            else OperationResponse.ALREADY_LOGGED
        )
        error_body = None if is_registration else active_account.active_session
        self.register_exception(
            OperationException(OperationResponse(error_code, error_body))
        )
        return True

    def _activate_account(self, login: str, account: object) -> Optional[Account]:
        if not isinstance(account, Account):
            self.register_exception(
                OperationException(
                    OperationResponse(OperationResponse.INCORRECT_RESPONSE)
                )
            )
            return None
        self.active_accounts[login] = account
        return account

    def _record_authentication_failure(
        self, response: OperationResponse, is_registration: bool
    ) -> None:
        expected_codes = {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.INCORRECT_RESPONSE,
            OperationResponse.ALREADY_LOGGED,
        }
        if is_registration:
            expected_codes.add(OperationResponse.ALREADY_INITIATED)
        else:
            expected_codes.add(OperationResponse.NO_USER_INCORRECT_PASSWORD)
        if response.code in expected_codes:
            exception_response = response
        else:
            exception_response = OperationResponse(
                OperationResponse.INCORRECT_RESPONSE, response
            )
        self.register_exception(OperationException(exception_response))

    def call_register(self, login: str, password: str) -> OperationResponse:
        auth_source = self.server_auth_data
        data_source = self.server_accounts_data
        if auth_source is None or data_source is None:
            return OperationResponse(OperationResponse.CONNECTION_ERROR)
        response = auth_source.register(login, password)
        if response.code == OperationResponse.SUCCEED:
            if isinstance(response.body, int):
                account = Account(login)
                account.active_session = response.body
                account.init_data_storage(data_source)
                return OperationResponse(OperationResponse.SUCCEED, account)
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

        if response.code in {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.ALREADY_INITIATED,
        }:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_login(self, login: str, password: str) -> OperationResponse:
        auth_source = self.server_auth_data
        data_source = self.server_accounts_data
        if auth_source is None or data_source is None:
            return OperationResponse(OperationResponse.CONNECTION_ERROR)
        response = auth_source.login(login, password)
        if response.code == OperationResponse.SUCCEED:
            if isinstance(response.body, int):
                account = Account(login)
                account.active_session = response.body
                account.init_data_storage(data_source)
                return OperationResponse(OperationResponse.SUCCEED, account)
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

        if response.code in {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NO_USER_INCORRECT_PASSWORD,
            OperationResponse.ALREADY_LOGGED,
        }:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_logout(self, account: Account) -> OperationResponse:
        auth_source = self.server_auth_data
        if auth_source is None:
            return OperationResponse(OperationResponse.CONNECTION_ERROR)
        session = account.get_active_session()
        if session is None:
            return OperationResponse(OperationResponse.NOT_LOGGED)

        response = auth_source.logout(account.get_login(), session)
        if response.code in {
            OperationResponse.SUCCEED,
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NOT_LOGGED,
            OperationResponse.INCORRECT_SESSION,
        }:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def logout(self, account: Account) -> bool:
        if account is None or not account.get_login():
            self.register_exception(
                OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
            )
            return False

        with self.accounts_lock:
            active_account = self.active_accounts.get(account.get_login())
            if active_account is None:
                self.register_exception(
                    OperationException(OperationResponse(OperationResponse.NOT_LOGGED))
                )
                return False

            response = self.call_logout(active_account)
            if response.code == OperationResponse.SUCCEED:
                del self.active_accounts[account.get_login()]
                return True

            if response.code in {
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.NOT_LOGGED,
                OperationResponse.INCORRECT_SESSION,
                OperationResponse.INCORRECT_RESPONSE,
            }:
                self.register_exception(OperationException(response))
            else:
                self.register_exception(
                    OperationException(
                        OperationResponse(
                            OperationResponse.INCORRECT_RESPONSE, response
                        )
                    )
                )
            return False

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
