from fastapi import APIRouter, status
from starlette.requests import Request

from game_store_api.application.order_service import OrderService
from game_store_api.presentation.models.order import CreateOrderRequest, OrderResponse

order_router = APIRouter(prefix="/api/orders", tags=["orders"])

order_service = OrderService()


@order_router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(body: CreateOrderRequest, request: Request) -> OrderResponse:
    # user_id is set by AuthMiddleware after validating the Bearer token.
    order = await order_service.purchase(
        user_id=request.state.user_id, product_id=body.product_id
    )
    return OrderResponse.from_entity(order)
