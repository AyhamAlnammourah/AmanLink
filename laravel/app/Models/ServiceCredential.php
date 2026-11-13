<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class ServiceCredential extends Model
{
    protected $fillable = ['provider', 'secret', 'enabled', 'updated_by'];
    protected $hidden = ['secret'];
    protected $casts = ['secret' => 'encrypted', 'enabled' => 'boolean'];
}
