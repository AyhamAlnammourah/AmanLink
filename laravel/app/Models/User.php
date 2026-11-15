<?php

namespace App\Models;

use Illuminate\Foundation\Auth\User as Authenticatable;
use Illuminate\Notifications\Notifiable;

class User extends Authenticatable
{
    public function prefersExpertView(): bool { return $this->experience_level === 'expert'; }

    protected static function booted(): void
    {
        static::deleting(function(self $user){$user->tokens()->delete();});
        static::forceDeleting(function (self $user) {
            $user->notifications()->delete();
            app(\App\Services\FamilyAlerts::class)->removeMemberAlerts($user->id);
        });
    }
    use Notifiable;
    use \Laravel\Sanctum\HasApiTokens;
    use \Illuminate\Database\Eloquent\SoftDeletes;

    protected $fillable = [
        'name', 'email', 'provider', 'provider_id', 'avatar',
    ];
    protected $hidden = ['remember_token','provider_id'];

    protected $casts = ['legal_accepted_at'=>'datetime', 'experience_level_chosen_at' => 'datetime', 'email_verified_at' => 'datetime', 'is_suspended' => 'boolean', 'scan_credits' => 'integer', 'daily_scan_limit' => 'integer', 'font_scale'=>'integer','simple_mode'=>'boolean','auto_read'=>'boolean','caregiver_complete'=>'boolean','deletion_requested_at'=>'datetime'];

    public function canUseFamilyCircle(): bool
    {
        return $this->provider === 'google' && $this->email_verified_at !== null && !$this->is_suspended;
    }

    public function isAdmin(): bool
    {
        $email = trim((string) config('amanlink.admin_email'));
        return $email !== '' && $this->provider === 'google' && $this->email_verified_at !== null
            && !$this->is_suspended && strcasecmp($this->email, $email) === 0;
    }

    public function scanResults()
    {
        return $this->hasMany(ScanResult::class);
    }

    public function getGoogleAvatarUrlAttribute(): ?string
    {
        if ($this->provider !== 'google' || !$this->avatar) return null;
        $url = parse_url($this->avatar);
        $host = strtolower($url['host'] ?? '');
        $trusted = $host === 'googleusercontent.com' || str_ends_with($host, '.googleusercontent.com')
            || $host === 'ggpht.com' || str_ends_with($host, '.ggpht.com');
        return ($url['scheme'] ?? '') === 'https' && $trusted && !isset($url['user']) && !isset($url['pass']) ? $this->avatar : null;
    }
}
