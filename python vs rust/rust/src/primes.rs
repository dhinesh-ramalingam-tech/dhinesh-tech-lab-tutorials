// Test 2 (Rust): same prime count as threads.py, 1 thread.
use std::time::Instant;
fn count_primes(lo: u64, hi: u64) -> u64 {
    let mut n = 0;
    for k in lo.max(2)..hi {
        let mut d = 2; let mut p = true;
        while d * d <= k { if k % d == 0 { p = false; break; } d += 1; }
        if p { n += 1; }
    }
    n
}
fn main() {
    let t = Instant::now();
    let r = count_primes(0, std::hint::black_box(300_000));
    println!("rust | primes below 300,000: {r} | 1 thread: {:.3} s", t.elapsed().as_secs_f64());
}
