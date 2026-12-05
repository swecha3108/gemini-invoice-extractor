from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: str = Field(description="What was sold, as written on the invoice")
    quantity: float = Field(description="Number of units")
    unit_price: float = Field(description="Price per unit, without currency symbol")
    amount: float = Field(description="Line total: quantity times unit price")


class Invoice(BaseModel):
    vendor_name: str = Field(description="Company that issued the invoice")
    invoice_number: str = Field(description="Invoice number or ID, exactly as printed")
    invoice_date: str = Field(description="Invoice date in YYYY-MM-DD format")
    currency: str = Field(description="3-letter currency code, for example USD or EUR")
    line_items: list[LineItem] = Field(description="Every line item on the invoice")
    subtotal: float = Field(description="Sum of line item amounts before tax")
    tax: float = Field(description="Total tax amount")
    total: float = Field(description="Final amount due")