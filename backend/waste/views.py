from rest_framework import generics, permissions
from .models import Material, Declaration
from .serializers import MaterialSerializer, DeclarationSerializer
from users.permissions import CanDeclareWaste


class MaterialListView(generics.ListAPIView):
    """Public list of recyclable materials and their coin rates."""
    queryset = Material.objects.all()
    serializer_class = MaterialSerializer
    permission_classes = [permissions.AllowAny]  # shown on the landing page


class DeclarationListCreateView(generics.ListCreateAPIView):
    serializer_class = DeclarationSerializer
    permission_classes = [CanDeclareWaste]

    def get_queryset(self):
        # Users only see their own declarations
        return Declaration.objects.filter(user=self.request.user).select_related("material").order_by("-created_at")
