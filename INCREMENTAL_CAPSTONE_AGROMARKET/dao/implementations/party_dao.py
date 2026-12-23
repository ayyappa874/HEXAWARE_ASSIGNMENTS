"""SQL Server DAO implementations for AppUser, Farmer, and Buyer."""

from typing import Any, List, Optional

from dao.implementations.base_dao import BaseSQLDAO
from dao.interfaces.dao_interfaces import IBuyerDAO, IFarmerDAO, IUserDAO
from entity.app_user import AppUser
from entity.buyer import Buyer
from entity.farmer import Farmer


class UserDAO(BaseSQLDAO, IUserDAO):
    """Persists RBAC portal user accounts in dbo.AppUser."""

    @staticmethod
    def _map(row: Any) -> AppUser:
        return AppUser(
            user_id=row[0],
            user_code=row[1],
            full_name=row[2],
            email=row[3],
            password_hash=row[4],
            user_role=row[5],
            account_status=row[6],
            linked_farmer_id=row[7],
            linked_buyer_id=row[8],
            created_at=row[9],
        )

    def create(self, user: AppUser, cursor: Any = None) -> AppUser:
        sql = """
            INSERT INTO dbo.AppUser
                (user_code, full_name, email, password_hash, user_role, account_status, linked_farmer_id, linked_buyer_id)
            OUTPUT INSERTED.user_id, INSERTED.user_code, INSERTED.full_name, INSERTED.email,
                   INSERTED.password_hash, INSERTED.user_role, INSERTED.account_status,
                   INSERTED.linked_farmer_id, INSERTED.linked_buyer_id, INSERTED.created_at
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        return self._execute_returning_one(
            sql,
            (
                user.user_code,
                user.full_name,
                user.email,
                user.password_hash,
                user.user_role,
                user.account_status,
                user.linked_farmer_id,
                user.linked_buyer_id,
            ),
            self._map,
            cursor=cursor,
        )

    def get_by_id(self, user_id: int) -> Optional[AppUser]:
        sql = """
            SELECT user_id, user_code, full_name, email, password_hash, user_role,
                   account_status, linked_farmer_id, linked_buyer_id, created_at
            FROM dbo.AppUser
            WHERE user_id = ?
        """
        return self._fetch_one(sql, (user_id,), self._map)

    def get_by_identifier(self, identifier: str) -> Optional[AppUser]:
        cleaned = identifier.strip()
        sql = """
            SELECT user_id, user_code, full_name, email, password_hash, user_role,
                   account_status, linked_farmer_id, linked_buyer_id, created_at
            FROM dbo.AppUser
            WHERE LOWER(email) = LOWER(?) OR UPPER(user_code) = UPPER(?)
        """
        return self._fetch_one(sql, (cleaned, cleaned), self._map)

    def get_all(self) -> List[AppUser]:
        sql = """
            SELECT user_id, user_code, full_name, email, password_hash, user_role,
                   account_status, linked_farmer_id, linked_buyer_id, created_at
            FROM dbo.AppUser
            ORDER BY user_id
        """
        return self._fetch_all(sql, (), self._map)

    def get_pending(self) -> List[AppUser]:
        sql = """
            SELECT user_id, user_code, full_name, email, password_hash, user_role,
                   account_status, linked_farmer_id, linked_buyer_id, created_at
            FROM dbo.AppUser
            WHERE account_status = N'PENDING'
            ORDER BY user_id
        """
        return self._fetch_all(sql, (), self._map)

    def update_status(
        self,
        user_id: int,
        account_status: str,
        linked_farmer_id: Optional[int] = None,
        linked_buyer_id: Optional[int] = None,
        cursor: Any = None,
    ) -> Optional[AppUser]:
        sql = """
            UPDATE dbo.AppUser
            SET account_status = ?,
                linked_farmer_id = COALESCE(?, linked_farmer_id),
                linked_buyer_id = COALESCE(?, linked_buyer_id)
            OUTPUT INSERTED.user_id, INSERTED.user_code, INSERTED.full_name, INSERTED.email,
                   INSERTED.password_hash, INSERTED.user_role, INSERTED.account_status,
                   INSERTED.linked_farmer_id, INSERTED.linked_buyer_id, INSERTED.created_at
            WHERE user_id = ?
        """
        return self._fetch_one(
            sql, (account_status, linked_farmer_id, linked_buyer_id, user_id), self._map, cursor=cursor
        )


class FarmerDAO(BaseSQLDAO, IFarmerDAO):
    """Persists Farmer records in dbo.Farmer."""

    @staticmethod
    def _map(row: Any) -> Farmer:
        return Farmer(
            farmer_id=row[0],
            farmer_name=row[1],
            phone=row[2],
            email=row[3],
            address=row[4],
            created_at=row[5],
        )

    def create(self, farmer: Farmer, cursor: Any = None) -> Farmer:
        sql = """
            INSERT INTO dbo.Farmer (farmer_name, phone, email, address)
            OUTPUT INSERTED.farmer_id, INSERTED.farmer_name, INSERTED.phone,
                   INSERTED.email, INSERTED.address, INSERTED.created_at
            VALUES (?, ?, ?, ?)
        """
        return self._execute_returning_one(
            sql, (farmer.farmer_name, farmer.phone, farmer.email, farmer.address), self._map, cursor=cursor
        )

    def get_by_id(self, farmer_id: int) -> Optional[Farmer]:
        sql = """
            SELECT farmer_id, farmer_name, phone, email, address, created_at
            FROM dbo.Farmer WHERE farmer_id = ?
        """
        return self._fetch_one(sql, (farmer_id,), self._map)

    def get_all(self) -> List[Farmer]:
        sql = """
            SELECT farmer_id, farmer_name, phone, email, address, created_at
            FROM dbo.Farmer ORDER BY farmer_id
        """
        return self._fetch_all(sql, (), self._map)

    def update(self, farmer_id: int, farmer: Farmer, cursor: Any = None) -> Optional[Farmer]:
        sql = """
            UPDATE dbo.Farmer
            SET farmer_name = ?, phone = ?, email = ?, address = ?
            OUTPUT INSERTED.farmer_id, INSERTED.farmer_name, INSERTED.phone,
                   INSERTED.email, INSERTED.address, INSERTED.created_at
            WHERE farmer_id = ?
        """
        return self._fetch_one(
            sql, (farmer.farmer_name, farmer.phone, farmer.email, farmer.address, farmer_id), self._map, cursor=cursor
        )

    def delete(self, farmer_id: int, cursor: Any = None) -> bool:
        return self._execute_rowcount("DELETE FROM dbo.Farmer WHERE farmer_id = ?", (farmer_id,), cursor=cursor) > 0


class BuyerDAO(BaseSQLDAO, IBuyerDAO):
    """Persists Buyer records in dbo.Buyer."""

    @staticmethod
    def _map(row: Any) -> Buyer:
        return Buyer(
            buyer_id=row[0],
            buyer_name=row[1],
            phone=row[2],
            email=row[3],
            address=row[4],
            created_at=row[5],
        )

    def create(self, buyer: Buyer, cursor: Any = None) -> Buyer:
        sql = """
            INSERT INTO dbo.Buyer (buyer_name, phone, email, address)
            OUTPUT INSERTED.buyer_id, INSERTED.buyer_name, INSERTED.phone,
                   INSERTED.email, INSERTED.address, INSERTED.created_at
            VALUES (?, ?, ?, ?)
        """
        return self._execute_returning_one(
            sql, (buyer.buyer_name, buyer.phone, buyer.email, buyer.address), self._map, cursor=cursor
        )

    def get_by_id(self, buyer_id: int) -> Optional[Buyer]:
        sql = """
            SELECT buyer_id, buyer_name, phone, email, address, created_at
            FROM dbo.Buyer WHERE buyer_id = ?
        """
        return self._fetch_one(sql, (buyer_id,), self._map)

    def get_all(self) -> List[Buyer]:
        sql = """
            SELECT buyer_id, buyer_name, phone, email, address, created_at
            FROM dbo.Buyer ORDER BY buyer_id
        """
        return self._fetch_all(sql, (), self._map)

    def update(self, buyer_id: int, buyer: Buyer, cursor: Any = None) -> Optional[Buyer]:
        sql = """
            UPDATE dbo.Buyer
            SET buyer_name = ?, phone = ?, email = ?, address = ?
            OUTPUT INSERTED.buyer_id, INSERTED.buyer_name, INSERTED.phone,
                   INSERTED.email, INSERTED.address, INSERTED.created_at
            WHERE buyer_id = ?
        """
        return self._fetch_one(
            sql, (buyer.buyer_name, buyer.phone, buyer.email, buyer.address, buyer_id), self._map, cursor=cursor
        )

    def delete(self, buyer_id: int, cursor: Any = None) -> bool:
        return self._execute_rowcount("DELETE FROM dbo.Buyer WHERE buyer_id = ?", (buyer_id,), cursor=cursor) > 0
