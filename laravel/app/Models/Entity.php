<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
final class Entity extends Model
{
    protected $guarded = ['id'];
    protected $casts = ['verified_at' => 'datetime'];
    public function domains() { return $this->hasMany(EntityDomain::class); }
    public function phones() { return $this->hasMany(EntityPhone::class); }
    public function channels() { return $this->hasMany(EntityReportingChannel::class); }
    public function notes() { return $this->hasMany(EntityNote::class); }
    public function scopePublished($query) { return $query->where('status','verified')->whereNotNull('source_url')->whereNotNull('verified_at')->whereNotNull('verified_by'); }
}
