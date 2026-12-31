"""Importing this package registers every table on Base.metadata."""

from app.models.account import AuthSession, EmailOtp, StoredFile, User, UserConsent
from app.models.base import Base
from app.models.business import (
    AgreementDocument,
    AgreementSignature,
    AgreementVersion,
    BankHistory,
    Business,
    SellerIdentity,
)
from app.models.catalog import Category, Product, ProductImage
from app.models.money import (
    Disbursement,
    LedgerEntry,
    Payment,
    PaymentProof,
    Payout,
    Reconciliation,
    Refund,
    WebhookEvent,
)
from app.models.order import Dispute, DisputeMessage, Order, OrderEvent, OrderItem
from app.models.support import (
    AdminAlert,
    AppSetting,
    AuditLog,
    EmailOutbox,
    JobState,
    RateLimit,
    Report,
    Ticket,
    TicketMessage,
)

__all__ = [
    "AdminAlert",
    "AgreementDocument",
    "AgreementSignature",
    "AgreementVersion",
    "AppSetting",
    "AuditLog",
    "AuthSession",
    "BankHistory",
    "Base",
    "Business",
    "Category",
    "Disbursement",
    "Dispute",
    "DisputeMessage",
    "EmailOtp",
    "EmailOutbox",
    "JobState",
    "LedgerEntry",
    "Order",
    "OrderEvent",
    "OrderItem",
    "Payment",
    "PaymentProof",
    "Payout",
    "Product",
    "ProductImage",
    "RateLimit",
    "Reconciliation",
    "Refund",
    "Report",
    "SellerIdentity",
    "StoredFile",
    "Ticket",
    "TicketMessage",
    "User",
    "UserConsent",
    "WebhookEvent",
]
