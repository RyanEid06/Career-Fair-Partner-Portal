from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from . import bookings
from .models import Booking
from .permissions import AdminOnly, current_access, is_admin
from .serializers import BookingSerializer


class BookingInput(serializers.Serializer):
    booth = serializers.IntegerField(min_value=1)
    note = serializers.CharField(
        required=False, allow_blank=True, max_length=1200, default=""
    )


class ReserveInput(BookingInput):
    company = serializers.IntegerField(min_value=1)


class DecisionInput(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approve", "decline"])
    note = serializers.CharField(
        required=False, allow_blank=True, max_length=1200, default=""
    )


@api_view(["GET", "POST"])
def booking_collection(request):
    if request.method == "GET":
        rows = Booking.objects.select_related("booth", "company")
        if not is_admin(request):
            rows = rows.filter(company_id=current_access(request).company_id)
        return Response(BookingSerializer(rows, many=True).data)
    access = current_access(request)
    if not access:
        return Response(
            {"detail": "Use Direct reservation as Career Office staff."}, status=403
        )
    if (
        "company" in request.data
        or "company_id" in request.data
        or "status" in request.data
    ):
        return Response(
            {"detail": "Company and booking status are assigned by the server."},
            status=400,
        )
    incoming = BookingInput(data=request.data)
    incoming.is_valid(raise_exception=True)
    row = bookings.open_request(
        request.user,
        access,
        incoming.validated_data["booth"],
        incoming.validated_data["note"],
    )
    return Response(BookingSerializer(row).data, status=201)


@api_view(["GET"])
def booking_detail(request, pk):
    rows = Booking.objects.select_related("booth", "company")
    if not is_admin(request):
        rows = rows.filter(company_id=current_access(request).company_id)
    return Response(BookingSerializer(get_object_or_404(rows, pk=pk)).data)


@api_view(["POST"])
@permission_classes([AdminOnly])
def decision(request, pk):
    incoming = DecisionInput(data=request.data)
    incoming.is_valid(raise_exception=True)
    data = incoming.validated_data
    booking = get_object_or_404(Booking, pk=pk)
    row = bookings.resolve(
        booking.booth_id,
        request.user,
        data["note"],
        request_id=pk,
        decline=data["decision"] == "decline",
    )
    return Response(BookingSerializer(row).data)


@api_view(["POST"])
@permission_classes([AdminOnly])
def reserve(request):
    incoming = ReserveInput(data=request.data)
    incoming.is_valid(raise_exception=True)
    data = incoming.validated_data
    row = bookings.resolve(
        data["booth"], request.user, data["note"], company_id=data["company"]
    )
    return Response(BookingSerializer(row).data, status=201)
