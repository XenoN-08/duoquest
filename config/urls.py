from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from core.views import (
    index,
    crud_page,
    catalog_list_view,
    api_auth_login,
    api_auth_register,
    api_auth_logout,
    api_switch_user,
    api_toggle_pro,
    api_toggle_prime,
    api_set_theme,
    api_update_profile,
    api_update_privacy,
    api_user_library,
    api_toggle_game_ownership,
    api_toggle_game_prime,
    api_shop_items,
    api_buy_shop_item,
    api_donate_topup,
    api_friends,
    api_search_friends,
    api_add_friend,
    api_rooms_list,
    api_create_room,
    api_join_room,
    api_invite_friend,
    api_room_status,
    api_room_cards,
    api_room_swipe,
    api_get_pedestals,
    api_toggle_pedestal,
    api_trophies_list,
    api_media_list,
    api_media_detail,
    api_update_room,
    api_delete_room,
    api_trophy_create,
    api_trophy_detail,
    api_exchange_currency,
    api_voice_toggle,
    project_guide,
    register_view,
    DuoQuestLoginView,
    activate_user_account,
    profile_view,
    room_delete_protected_view,
    session_cookies_dashboard,
    api_set_cookie_view,
    api_delete_cookie_view,
    api_session_action_view
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', index, name='home'),
    path('catalog/', catalog_list_view, name='catalog_list'),
    path('crud/', crud_page, name='crud_page'),
    path('guide/', project_guide, name='project_guide'),
    path('sessions-cookies/', session_cookies_dashboard, name='sessions_cookies_dashboard'),

    # Standard Django Authentication Views (Отчет & Лабораторная работа)
    path('register/', register_view, name='register'),
    path('login/', DuoQuestLoginView.as_view(), name='login'),
    path('logout/', api_auth_logout, name='logout'),
    path('activate/<str:uidb64>/<str:token>/', activate_user_account, name='activate_user'),
    path('profile/', profile_view, name='profile'),
    path('rooms/<str:code>/protected-delete/', room_delete_protected_view, name='room_delete_protected'),

    # Sessions & Cookies Demonstration APIs
    path('api/cookies/set/', api_set_cookie_view, name='api_set_cookie'),
    path('api/cookies/delete/', api_delete_cookie_view, name='api_delete_cookie'),
    path('api/sessions/action/', api_session_action_view, name='api_session_action'),

    # REST APIs: Auth & User
    path('api/auth/login/', api_auth_login, name='api_auth_login'),
    path('api/auth/register/', api_auth_register, name='api_auth_register'),
    path('api/auth/logout/', api_auth_logout, name='api_auth_logout'),
    path('api/me/switch_user/', api_switch_user, name='api_switch_user'),
    path('api/me/toggle_pro/', api_toggle_pro, name='api_toggle_pro'),
    path('api/me/toggle_prime/', api_toggle_prime, name='api_toggle_prime'),
    path('api/me/set_theme/', api_set_theme, name='api_set_theme'),

    # User Settings & Privacy
    path('api/settings/profile/', api_update_profile, name='api_update_profile'),
    path('api/settings/privacy/', api_update_privacy, name='api_update_privacy'),
    path('api/settings/library/', api_user_library, name='api_user_library'),
    path('api/settings/library/<int:media_id>/toggle/', api_toggle_game_ownership, name='api_toggle_game_ownership'),
    path('api/settings/library/<int:media_id>/prime/', api_toggle_game_prime, name='api_toggle_game_prime'),

    # Shop & Economy
    path('api/shop/items/', api_shop_items, name='api_shop_items'),
    path('api/shop/buy/', api_buy_shop_item, name='api_buy_shop_item'),
    path('api/shop/donate/', api_donate_topup, name='api_donate_topup'),
    path('api/shop/exchange/', api_exchange_currency, name='api_exchange_currency'),
    
    # Friends & Search by ID
    path('api/friends/', api_friends, name='api_friends'),
    path('api/friends/search/', api_search_friends, name='api_search_friends'),
    path('api/friends/add/', api_add_friend, name='api_add_friend'),

    # Rooms & Lobbies (CRUD: Read, Create, Update, Delete)
    path('api/rooms/', api_rooms_list, name='api_rooms_list'),
    path('api/rooms/create/', api_create_room, name='api_create_room'),
    path('api/rooms/join/', api_join_room, name='api_join_room'),
    path('api/rooms/<str:code>/voice/', api_voice_toggle, name='api_voice_toggle'),
    path('api/rooms/<str:code>/invite/', api_invite_friend, name='api_invite_friend'),
    path('api/rooms/<str:code>/status/', api_room_status, name='api_room_status'),
    path('api/rooms/<str:code>/cards/', api_room_cards, name='api_room_cards'),
    path('api/rooms/<str:code>/swipe/', api_room_swipe, name='api_room_swipe'),
    path('api/rooms/<str:code>/update/', api_update_room, name='api_update_room'),
    path('api/rooms/<str:code>/delete/', api_delete_room, name='api_delete_room'),

    # Trophies & Pedestals (CRUD: Read, Create, Update, Delete)
    path('api/pedestals/', api_get_pedestals, name='api_get_pedestals'),
    path('api/pedestals/<int:pedestal_id>/toggle/', api_toggle_pedestal, name='api_toggle_pedestal'),
    path('api/trophies/', api_trophies_list, name='api_trophies_list'),
    path('api/trophies/create/', api_trophy_create, name='api_trophy_create'),
    path('api/trophies/<int:trophy_id>/', api_trophy_detail, name='api_trophy_detail'),
    path('api/trophies/<int:trophy_id>/update/', api_trophy_detail, name='api_trophy_update'),
    path('api/trophies/<int:trophy_id>/delete/', api_trophy_detail, name='api_trophy_delete'),

    # Media Catalog (CRUD via Django ORM: Create, Read, Update, Delete)
    path('api/media/', api_media_list, name='api_media_list'),
    path('api/media/<int:item_id>/', api_media_detail, name='api_media_detail'),
    path('api/media/<int:item_id>/update/', api_media_detail, name='api_media_update'),
    path('api/media/<int:item_id>/delete/', api_media_detail, name='api_media_delete'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / 'static')
