<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
final class ConsentLog extends Model {
 public $timestamps=false;
 protected $guarded=['id'];
 protected $casts=['granted'=>'boolean','recorded_at'=>'datetime'];
 protected static function booted():void {
  static::updating(fn()=>throw new \LogicException('Consent receipts are append-only.'));
 }
}
