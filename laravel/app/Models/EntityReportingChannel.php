<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
final class EntityReportingChannel extends Model { protected $guarded=['id']; protected $casts=['verified_at'=>'datetime']; }
