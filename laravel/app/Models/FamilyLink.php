<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class FamilyLink extends Model
{
    protected $guarded = ['id'];
    protected $casts = ['expires_at' => 'datetime'];
    public function member() { return $this->belongsTo(User::class, 'user_id'); }
    public function guardian() { return $this->belongsTo(User::class, 'guardian_id'); }
}
