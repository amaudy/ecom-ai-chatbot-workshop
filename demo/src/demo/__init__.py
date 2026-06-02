"""ecom-chatbot: a grounded Thai e-commerce AI chatbot reference demo.

Core principle, reinforced everywhere in this package:

    The LLM orchestrates and phrases; mock authoritative tools own the facts.

The assistant must never invent prices, stock, order status, or promotions.
It only states what a tool returned. The worst failure mode is being
*confidently wrong*, so the whole design pushes facts into tools and keeps the
model responsible only for tool selection and natural-language phrasing.
"""

__version__ = "0.1.0"
