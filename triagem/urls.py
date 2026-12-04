from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='triagem/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', views.menu_inicial, name='menu_inicial'),
    path('triagem/', views.triagem_entrega, name='triagem_entrega'),
    path('resultado/<int:entrega_id>/', views.resultado_atendimento, name='resultado_atendimento'),
    path('estoque/', views.estoque_fefo, name='estoque_fefo'),
    path('relatorio/', views.relatorio_mensal, name='relatorio_mensal'),
]
