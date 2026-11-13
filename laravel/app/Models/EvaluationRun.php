<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class EvaluationRun extends Model
{
    protected $guarded = ['id'];
    protected $casts = ['report' => 'encrypted:array'];
}
