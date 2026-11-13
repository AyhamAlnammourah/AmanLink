<?php

namespace Tests\Feature;

use Illuminate\Support\Facades\DB;
use Tests\TestCase;

class SqliteConnectionSettingsTest extends TestCase
{
    public function test_file_database_has_persistent_wal_and_connection_busy_timeout(): void
    {
        $directory = storage_path('framework/testing');
        if (!is_dir($directory)) mkdir($directory, 0700, true);
        $path = tempnam($directory, 'wal-probe-');
        $this->assertNotFalse($path);
        $configuration = [...config('database.connections.sqlite'), 'database' => $path, 'url' => null];
        config(['database.connections.wal_probe' => $configuration]);
        try {
            $connection = DB::connection('wal_probe');
            $this->assertSame('wal', strtolower($connection->selectOne('PRAGMA journal_mode')->journal_mode));
            $this->assertSame(5000, (int) $connection->selectOne('PRAGMA busy_timeout')->timeout);
            $connection->statement('CREATE TABLE probe (id INTEGER PRIMARY KEY)');
            $connection->table('probe')->insert(['id' => 1]);
            DB::purge('wal_probe');
            $connection = DB::connection('wal_probe');
            $this->assertSame('wal', strtolower($connection->selectOne('PRAGMA journal_mode')->journal_mode));
            $this->assertSame(5000, (int) $connection->selectOne('PRAGMA busy_timeout')->timeout);
            $this->assertSame(1, $connection->table('probe')->count());
        } finally {
            DB::purge('wal_probe');
            foreach ([$path, $path.'-wal', $path.'-shm'] as $file) if (is_file($file)) unlink($file);
        }
    }

    public function test_memory_database_keeps_busy_timeout_without_pretending_to_use_wal(): void
    {
        config(['database.connections.memory_probe' => [...config('database.connections.sqlite'), 'database' => ':memory:', 'url' => null]]);
        try {
            $connection = DB::connection('memory_probe');
            $this->assertSame('memory', strtolower($connection->selectOne('PRAGMA journal_mode')->journal_mode));
            $this->assertSame(5000, (int) $connection->selectOne('PRAGMA busy_timeout')->timeout);
        } finally { DB::purge('memory_probe'); }
    }
}
