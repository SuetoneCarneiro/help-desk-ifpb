from django.urls import path

from . import views

app_name = "tickets"

urlpatterns = [
    path("chamados/", views.MyTicketListView.as_view(), name="list"),
    path("chamados/novo/", views.ticket_create, name="create"),
    path("chamados/<int:pk>/", views.TicketDetailView.as_view(), name="detail"),
    path("chamados/<int:pk>/cancelar/", views.ticket_cancel, name="cancel"),
    path("chamados/<int:pk>/atribuir/", views.ticket_assign, name="assign"),
    path("chamados/<int:pk>/recusar/", views.ticket_refuse, name="refuse"),
    path("fila/", views.TicketQueueView.as_view(), name="queue"),
]
