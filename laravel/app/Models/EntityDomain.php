<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
final class EntityDomain extends Model { protected $guarded=['id']; protected $casts=['verified_at'=>'datetime','checked_at'=>'datetime','check_metadata'=>'array','allow_health_checks'=>'boolean']; public function entity(){return $this->belongsTo(Entity::class);} }
