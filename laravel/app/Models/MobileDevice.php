<?php
namespace App\Models;
use Illuminate\Database\Eloquent\Model;
final class MobileDevice extends Model {
    protected $guarded=['id'];
    protected $hidden=['push_token','token_hash','personal_access_token_id'];
    protected $casts=['push_token'=>'encrypted'];
}
