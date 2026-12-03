from django.contrib import admin
from .models import (
    UserProfile, Friendship, Room, RoomMember,
    MediaItem, UserGameLibrary, Swipe, Match, Trophy, UserPedestal, ShopItem
)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'tag_id', 'is_pro', 'coins', 'crystals', 'hall_skin', 'has_cs_prime', 'platform')
    list_filter = ('is_pro', 'hall_skin', 'has_cs_prime', 'platform')
    search_fields = ('user__username', 'tag_id', 'discord_tag', 'steam_id')

@admin.register(UserGameLibrary)
class UserGameLibraryAdmin(admin.ModelAdmin):
    list_display = ('user', 'media_item', 'is_owned', 'hours_played', 'has_prime_license')
    list_filter = ('is_owned', 'has_prime_license')
    search_fields = ('user__username', 'media_item__title')

@admin.register(Friendship)
class FriendshipAdmin(admin.ModelAdmin):
    list_display = ('user', 'friend', 'status', 'created_at')
    list_filter = ('status', 'created_at')

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('code', 'title', 'host', 'game_item', 'content_type', 'max_players', 'req_prime', 'created_at')
    list_filter = ('content_type', 'privacy', 'req_prime', 'created_at')
    search_fields = ('code', 'title', 'host__username')

@admin.register(RoomMember)
class RoomMemberAdmin(admin.ModelAdmin):
    list_display = ('room', 'user', 'is_ready', 'joined_at')
    list_filter = ('is_ready', 'joined_at')

@admin.register(MediaItem)
class MediaItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'media_type', 'rating', 'max_lobby_players', 'requires_prime', 'release_year')
    list_filter = ('media_type', 'requires_prime', 'release_year')
    search_fields = ('title', 'description', 'genres')

@admin.register(Swipe)
class SwipeAdmin(admin.ModelAdmin):
    list_display = ('room', 'user', 'media_item', 'is_liked', 'created_at')
    list_filter = ('is_liked', 'created_at')

@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ('room', 'media_item', 'matched_at')
    list_filter = ('matched_at',)

@admin.register(Trophy)
class TrophyAdmin(admin.ModelAdmin):
    list_display = ('title', 'media_item', 'tier', 'rarity', 'model_key', 'required_value', 'icon_emoji')
    list_filter = ('tier', 'rarity', 'model_key')
    search_fields = ('title', 'media_item__title', 'condition_desc')

@admin.register(UserPedestal)
class UserPedestalAdmin(admin.ModelAdmin):
    list_display = ('user', 'slot_index', 'trophy', 'is_unlocked', 'completed_at')
    list_filter = ('is_unlocked', 'slot_index')
    ordering = ('user', 'slot_index')

@admin.register(ShopItem)
class ShopItemAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'price_coins', 'price_crystals', 'icon_emoji', 'badge')
    list_filter = ('category',)
    search_fields = ('title', 'description')
