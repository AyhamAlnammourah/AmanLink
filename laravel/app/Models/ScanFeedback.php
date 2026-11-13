<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
final class ScanFeedback extends Model {
 protected $table='scan_feedback';protected $guarded=['id'];protected $hidden=['raw_sample'];
 protected $casts=['raw_sample'=>'encrypted:array','has_raw'=>'boolean','raw_expires_at'=>'datetime','reviewed_at'=>'datetime'];
}
