// Test 1 (Rust): the same agent-step glue: parse tool call -> validate (typed) -> run tool -> serialize.
use serde::{Deserialize, Serialize};
use std::time::Instant;

#[derive(Deserialize)]
struct GstArgs { amount: f64, #[serde(default = "d18")] rate: f64 }
fn d18() -> f64 { 18.0 }
#[derive(Deserialize)]
struct ToolCall { name: String, arguments: serde_json::Value }
#[derive(Serialize)]
struct GstResult { base_price: f64, cgst: f64, sgst: f64, total_price: f64 }

fn calculate_gst(a: GstArgs) -> GstResult {
    let gst = a.amount * a.rate / 100.0;
    GstResult { base_price: a.amount, cgst: gst / 2.0, sgst: gst / 2.0, total_price: a.amount + gst }
}

fn step(raw: &str) -> String {
    let call: ToolCall = serde_json::from_str(raw).unwrap();
    match call.name.as_str() {
        "calculate_gst" => {
            let args: GstArgs = serde_json::from_value(call.arguments).unwrap();
            serde_json::to_string(&calculate_gst(args)).unwrap()
        }
        _ => panic!("unknown tool"),
    }
}

fn main() {
    let raw = std::hint::black_box(r#"{"name": "calculate_gst", "arguments": {"amount": 1000, "rate": 18}}"#);
    for _ in 0..5000 { std::hint::black_box(step(raw)); }
    let n = 200_000;
    let t = Instant::now();
    let mut out = String::new();
    for _ in 0..n { out = std::hint::black_box(step(raw)); }
    let us = t.elapsed().as_secs_f64() / n as f64 * 1e6;
    println!("rust | one agent step (parse+validate+tool+serialize): {us:.2} µs");
    println!("result: {out}");
}
