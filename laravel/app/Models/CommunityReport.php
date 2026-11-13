<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
class CommunityReport extends Model {protected $guarded=['id'];protected $casts=['target'=>'encrypted','description'=>'encrypted'];}
