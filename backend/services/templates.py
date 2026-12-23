ALU_RTL = r"""`timescale 1ns/1ps

module alu4 (
    input logic [3:0] A,
    input logic [3:0] B,
    input logic [1:0] OP,
    output logic [3:0] Y
);

always_comb begin
    case (OP)
        2'b00: Y = A + B;
        2'b01: Y = A - B;
        2'b10: Y = A & B;
        2'b11: Y = A | B;
        default: Y = 4'b0000;
    endcase
end

endmodule
"""

ALU_TB = r"""`timescale 1ns/1ps

module alu4_tb;

logic [3:0] A, B;
logic [1:0] OP;
logic [3:0] Y;

integer tests;
integer passed;

alu4 dut (
    .A(A),
    .B(B),
    .OP(OP),
    .Y(Y)
);

task check;
    input [3:0] a_i;
    input [3:0] b_i;
    input [1:0] op_i;
    input [3:0] expected;
    begin
        A = a_i;
        B = b_i;
        OP = op_i;
        #1;
        tests = tests + 1;

        if (Y === expected) begin
            passed = passed + 1;
            $display("PASS: A=%h B=%h OP=%b Y=%h", A, B, OP, Y);
        end else begin
            $display("FAIL: A=%h B=%h OP=%b Expected=%h Actual=%h",
                     A, B, OP, expected, Y);
        end
    end
endtask

initial begin
    tests = 0;
    passed = 0;

    check(4'h3, 4'h2, 2'b00, 4'h5);
    check(4'h7, 4'h2, 2'b00, 4'h9);
    check(4'h7, 4'h2, 2'b01, 4'h5);
    check(4'hA, 4'h5, 2'b01, 4'h5);
    check(4'b1100, 4'b1010, 2'b10, 4'b1000);
    check(4'b1100, 4'b1010, 2'b11, 4'b1110);

    $display("SUMMARY: %0d/%0d tests passed", passed, tests);

    if (passed == tests)
        $display("VELTRIX_STATUS: PASS");
    else
        $display("VELTRIX_STATUS: FAIL");

    $finish;
end

endmodule
"""
