"""
Trade Simulation Data Models (Architecture §70–71 / ADR 0011).
"""

import time
import uuid
from dataclasses import dataclass, field
from typing import Any

FOREX_CURRENCIES = {
    "EUR", "USD", "GBP", "AUD", "NZD", "CAD", "CHF", "JPY",
    "SGD", "HKD", "TRY", "MXN", "SEK", "NOK", "PLN", "CNH", "ZAR",
}

CRYPTO_TOKENS = {
    "BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "BNB", "AVAX",
    "DOT", "LINK", "MATIC", "NEAR", "LTC", "BCH", "UNI", "ATOM",
    "SHIB", "PEPE", "ALGO", "FTM", "FIL", "TRX",
}

INDEX_TOKENS = {
    "SPX", "US500", "NAS100", "NDX", "US30", "DJI", "DJ30",
    "GER40", "DAX", "UK100", "JP225", "NIKKEI",
}


@dataclass
class Order:
    order_id: str
    symbol: str
    side: str  # "BUY" or "SELL"
    order_type: str  # "MARKET", "LIMIT", "STOP"
    quantity: float
    price: float = 0.0
    stop_loss: float | None = None
    take_profit: float | None = None
    trailing_stop_pips: float | None = None
    status: str = "PENDING"  # "PENDING", "FILLED", "CANCELLED", "REJECTED"
    created_at: float = field(default_factory=time.time)
    filled_at: float | None = None
    filled_price: float | None = None
    user_id: str = "local_default"
    is_demo: bool = False
    leverage: float = 100.0
    required_margin: float = 0.0
    liquidation_price: float | None = None
    bankruptcy_price: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "order_id": self.order_id,
            "symbol": self.symbol,
            "side": self.side,
            "order_type": self.order_type,
            "quantity": self.quantity,
            "price": self.price,
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "trailing_stop_pips": self.trailing_stop_pips,
            "status": self.status,
            "created_at": self.created_at,
            "filled_at": self.filled_at,
            "filled_price": self.filled_price,
            "user_id": self.user_id,
            "is_demo": self.is_demo,
            "leverage": self.leverage,
            "required_margin": round(self.required_margin, 2),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Order":
        return cls(
            order_id=data.get("order_id") or f"ord_{uuid.uuid4().hex[:8]}",
            symbol=data.get("symbol", ""),
            side=data.get("side", "BUY").upper(),
            order_type=data.get("order_type", "MARKET").upper(),
            quantity=float(data.get("quantity", 1.0)),
            price=float(data.get("price", 0.0)),
            stop_loss=float(data["stop_loss"]) if data.get("stop_loss") is not None else None,
            take_profit=float(data["take_profit"]) if data.get("take_profit") is not None else None,
            trailing_stop_pips=float(data["trailing_stop_pips"]) if data.get("trailing_stop_pips") is not None else None,
            status=data.get("status", "PENDING"),
            created_at=float(data.get("created_at", time.time())),
            filled_at=float(data["filled_at"]) if data.get("filled_at") is not None else None,
            filled_price=float(data["filled_price"]) if data.get("filled_price") is not None else None,
            user_id=data.get("user_id", "local_default"),
            is_demo=bool(data.get("is_demo", False)),
            leverage=float(data.get("leverage", 100.0)),
            required_margin=float(data.get("required_margin", 0.0)),
        )


def get_default_leverage(symbol: str) -> float:
    """Return institutional standard default leverage for an asset class (ADR 0011)."""
    sym = symbol.upper().replace("=X", "").replace("-USD", "").replace("/", "").replace("_", "").replace("-", "").strip()
    if any(m in sym for m in ("XAU", "GOLD", "XAG", "SILVER", "OIL", "WTI", "BRENT", "USOIL", "UKOIL")):
        return 50.0
    if any(idx in sym for idx in INDEX_TOKENS):
        return 20.0
    if any(tok in sym for tok in CRYPTO_TOKENS) or sym.endswith(("USDT", "USDC")):
        return 20.0
    if len(sym) == 6 and sym[:3] in FOREX_CURRENCIES and sym[3:6] in FOREX_CURRENCIES:
        return 100.0
    return 5.0


def get_symbol_contract_details(symbol: str, price: float = 0.0) -> tuple[float, float]:
    """Return (contract_size, pip_size) matching ADR 0011 specification matrix."""
    sym = symbol.upper().replace("=X", "").replace("-USD", "").replace("/", "").replace("_", "").replace("-", "").strip()

    # 1. Precious Metals & Commodities
    if "XAU" in sym or "GOLD" in sym:
        return 100.0, 0.01
    if "XAG" in sym or "SILVER" in sym:
        return 5000.0, 0.001
    if any(c in sym for c in ("OIL", "WTI", "BRENT", "USOIL", "UKOIL")):
        return 1000.0, 0.01

    # 2. Stock Indices
    if any(idx in sym for idx in INDEX_TOKENS):
        return 1.0, 0.1

    # 3. Cryptocurrencies (BTC, ETH, SOL, XRP, DOGE, etc., or ending with USDT / USDC / USD)
    is_crypto = (
        any(tok in sym for tok in CRYPTO_TOKENS)
        or sym.endswith(("USDT", "USDC"))
        or (sym.endswith("USD") and any(sym.startswith(tok) for tok in CRYPTO_TOKENS))
        or price > 10000.0
    )
    if is_crypto:
        if price >= 1000.0:
            pip = 1.0
        elif price >= 1.0:
            pip = 0.01
        else:
            pip = 0.0001
        return 1.0, pip

    # 4. Forex Currency Pairs (Strict ISO 4217 Pair Validation)
    if len(sym) == 6 and sym[:3] in FOREX_CURRENCIES and sym[3:6] in FOREX_CURRENCIES:
        if "JPY" in sym:
            return 100_000.0, 0.01
        return 100_000.0, 0.0001

    # 5. Equities / Stocks / Fallback (e.g. AAPL, TSLA, NVDA)
    if price > 1000.0:
        return 1.0, 1.0
    return 1.0, 0.01 if price >= 1.0 else 0.0001


def calculate_required_margin(
    symbol: str, quantity: float, price: float, leverage: float | None = None
) -> float:
    """Calculate required margin collateral for an order/position."""
    contract_size, _ = get_symbol_contract_details(symbol, price)
    eff_leverage = leverage if (leverage is not None and leverage > 0) else get_default_leverage(symbol)
    notional = quantity * contract_size * price
    return round(notional / eff_leverage, 2)


def calculate_position_bankruptcy_price(
    symbol: str,
    side: str,
    entry_price: float,
    leverage: float | None = None,
    quantity: float = 1.0,
    account_balance: float | None = None,
) -> float:
    """Calculate price where equity drops to 0 (bankruptcy price, ADR 0012)."""
    if entry_price <= 0:
        return 0.0
    is_long = str(side).upper() in ("LONG", "BUY")
    contract_size, _ = get_symbol_contract_details(symbol, entry_price)
    eff_leverage = leverage if (leverage is not None and leverage > 0) else get_default_leverage(symbol)

    if account_balance is not None and quantity > 0 and contract_size > 0:
        buffer = max(0.0, float(account_balance))
        price_move = buffer / (quantity * contract_size)
        raw = (entry_price - price_move) if is_long else (entry_price + price_move)
        return round(max(0.0, raw), 5)

    move_ratio = 1.0 / eff_leverage
    raw = entry_price * (1.0 - move_ratio) if is_long else entry_price * (1.0 + move_ratio)
    return round(max(0.0, raw), 5)


def calculate_position_liquidation_price(
    symbol: str,
    side: str,
    entry_price: float,
    leverage: float | None = None,
    stop_out_percent: float = 30.0,
    quantity: float = 1.0,
    account_balance: float | None = None,
    required_margin: float | None = None,
) -> float:
    """Calculate stop-out liquidation price (isolated or cross-margin, ADR 0012)."""
    if entry_price <= 0:
        return 0.0
    is_long = str(side).upper() in ("LONG", "BUY")
    contract_size, _ = get_symbol_contract_details(symbol, entry_price)
    eff_leverage = leverage if (leverage is not None and leverage > 0) else get_default_leverage(symbol)
    stop_out_ratio = float(stop_out_percent) / 100.0

    if account_balance is not None and quantity > 0 and contract_size > 0:
        eff_margin = (
            float(required_margin)
            if (required_margin is not None and required_margin > 0)
            else (quantity * contract_size * entry_price) / eff_leverage
        )
        maintenance_margin = eff_margin * stop_out_ratio
        buffer = float(account_balance) - maintenance_margin
        price_move = buffer / (quantity * contract_size)
        raw = (entry_price - price_move) if is_long else (entry_price + price_move)
        return round(max(0.0, raw), 5)

    move_ratio = max(0.0, 1.0 - stop_out_ratio) / eff_leverage
    raw = entry_price * (1.0 - move_ratio) if is_long else entry_price * (1.0 + move_ratio)
    return round(max(0.0, raw), 5)


def get_pip_size(symbol: str, price: float = 0.0) -> float:
    _, pip_size = get_symbol_contract_details(symbol, price)
    return pip_size


def get_contract_multiplier(symbol: str, quantity: float = 1.0, price: float = 0.0) -> float:
    contract_size, _ = get_symbol_contract_details(symbol, price)
    return contract_size


@dataclass
class Position:
    position_id: str
    symbol: str
    side: str  # "LONG" or "SHORT"
    quantity: float
    entry_price: float
    current_price: float
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    stop_loss: float | None = None
    take_profit: float | None = None
    trailing_stop_pips: float | None = None
    highest_price: float = 0.0
    lowest_price: float = 0.0
    opened_at: float = field(default_factory=time.time)
    closed_at: float | None = None
    status: str = "OPEN"  # "OPEN", "CLOSED"
    user_id: str = "local_default"
    is_demo: bool = False
    leverage: float = 100.0
    required_margin: float = 0.0
    liquidation_price: float | None = None
    bankruptcy_price: float | None = None

    def update_pnl(
        self,
        market_price: float,
        pip_size: float | None = None,
        high_price: float | None = None,
        low_price: float | None = None,
    ) -> None:
        self.current_price = market_price
        contract_size, def_pip = get_symbol_contract_details(self.symbol, self.entry_price)
        eff_pip_size = pip_size if pip_size is not None else def_pip
        multiplier = contract_size
        price_diff = (market_price - self.entry_price) if self.side == "LONG" else (self.entry_price - market_price)
        self.unrealized_pnl = price_diff * self.quantity * multiplier

        if self.side == "LONG":
            peak = max(market_price, high_price) if high_price is not None else market_price
            if peak > self.highest_price or self.highest_price == 0.0:
                self.highest_price = peak
            if self.trailing_stop_pips and self.trailing_stop_pips > 0:
                new_sl = self.highest_price - (self.trailing_stop_pips * eff_pip_size)
                if self.stop_loss is None or new_sl > self.stop_loss:
                    self.stop_loss = new_sl
        else:  # SHORT
            trough = min(market_price, low_price) if low_price is not None else market_price
            if trough < self.lowest_price or self.lowest_price == 0.0:
                self.lowest_price = trough
            if self.trailing_stop_pips and self.trailing_stop_pips > 0:
                new_sl = self.lowest_price + (self.trailing_stop_pips * eff_pip_size)
                if self.stop_loss is None or new_sl < self.stop_loss:
                    self.stop_loss = new_sl

    def to_dict(self) -> dict[str, Any]:
        pip_size = get_pip_size(self.symbol, self.entry_price)
        price_diff = (self.current_price - self.entry_price) if self.side == "LONG" else (self.entry_price - self.current_price)
        pips = (price_diff / pip_size) if pip_size > 0 else 0.0
        return {
            "position_id": self.position_id,
            "symbol": self.symbol,
            "side": self.side,
            "quantity": self.quantity,
            "lot_size": self.quantity,
            "entry_price": self.entry_price,
            "current_price": self.current_price,
            "unrealized_pnl": round(self.unrealized_pnl, 2),
            "pips": round(pips, 1),
            "realized_pnl": round(self.realized_pnl, 2),
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "trailing_stop_pips": self.trailing_stop_pips,
            "opened_at": self.opened_at,
            "closed_at": self.closed_at,
            "status": self.status,
            "user_id": self.user_id,
            "is_demo": self.is_demo,
            "leverage": self.leverage,
            "required_margin": round(self.required_margin, 2),
            "liquidation_price": self.liquidation_price,
            "bankruptcy_price": self.bankruptcy_price,
        }


@dataclass
class AccountSummary:
    balance: float = 10000.0
    equity: float = 10000.0
    margin_used: float = 0.0
    free_margin: float = 10000.0
    margin_level: float = 0.0  # Percentage e.g. 500.0% (0.0 means 0 margin used / safe)
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    total_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate: float = 0.0
    open_positions: int = 0

    def update_totals(self) -> None:
        self.equity = round(self.balance + self.unrealized_pnl, 2)
        self.free_margin = round(self.equity - self.margin_used, 2)
        if self.margin_used > 0:
            self.margin_level = round((self.equity / self.margin_used) * 100.0, 1)
        else:
            self.margin_level = 0.0
        if self.total_trades > 0:
            self.win_rate = round((self.winning_trades / self.total_trades) * 100.0, 1)
        else:
            self.win_rate = 0.0

    def to_dict(self) -> dict[str, Any]:
        self.update_totals()
        return {
            "balance": round(self.balance, 2),
            "equity": round(self.equity, 2),
            "margin_used": round(self.margin_used, 2),
            "free_margin": round(self.free_margin, 2),
            "margin_level": round(self.margin_level, 1),
            "unrealized_pnl": round(self.unrealized_pnl, 2),
            "realized_pnl": round(self.realized_pnl, 2),
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "win_rate": self.win_rate,
            "open_positions": self.open_positions,
        }
