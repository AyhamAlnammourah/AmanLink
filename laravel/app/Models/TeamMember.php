<?php
namespace App\Models;
final class TeamMember extends \Illuminate\Database\Eloquent\Model {protected $guarded=['id'];protected $casts=['published'=>'boolean','sort_order'=>'integer'];}
