<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class ScanCase extends Model
{
    protected $guarded = ['id'];
    protected $casts = ['snapshot' => 'encrypted:array'];
}
