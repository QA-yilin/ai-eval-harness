//MCP工具链测试脚本

import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import fs from "fs";
import path from "path";

// __dirname 是 mcp-tools目录，../向上跳一级，指向项目根，根下面创建workspace
const workspaceDir = path.join(__dirname, "../workspace");

if (!fs.existsSync(workspaceDir)) {
  fs.mkdirSync(workspaceDir, { recursive: true });
  console.log(`✅ 沙盒目录已创建：${workspaceDir}`);
}

/**
 * MCP 测试用例：拉取工具列表、调用文件读取工具、校验异常
 */
async function main() {
  // ⚠️ 这里必须传变量 workspaceDir（绝对路径），不要再写 "./workspace"！
  const transport = new StdioClientTransport({
    command: "npx",
    args: ["@modelcontextprotocol/server-filesystem", workspaceDir]
  });

  const client = new Client({
    name: "agent-test-client",
    version: "1.0.0"
  });
  try {
    await client.connect(transport);
    console.log("✅ MCP 连接成功");
    // 1. 获取工具列表（这行保留不动！）
    const toolsResp = await client.listTools();
    console.log("\n可用工具列表：");
    for (const t of toolsResp.tools) {
      console.log(` - ${t.name}: ${t.title}`);
    }

    // ==========【这里粘贴之前那一大段业务测试代码，不需要改动】==========
    // -------- 写入测试 write_file --------
    console.log("\n===== 1. write_file 创建 test_write.txt =====");
    const writeRes = await client.callTool({
      name: "write_file",
      arguments: {
        path: "test_write.txt",
        content: "初始写入内容：MCP文件写入测试\n"
      }
    });
    console.log("write_file 返回：", JSON.stringify(writeRes, null, 2));
    // -------- 追加测试 append_file --------
    console.log("\n===== 2. append_file 追加一行内容 =====");
    const appendRes = await client.callTool({
      name: "append_file",
      arguments: {
        path: "test_write.txt",
        content: "追加一行：append_file 追加写入测试\n"
      }
    });
    console.log("append_file 返回：", JSON.stringify(appendRes, null, 2));
    // -------- 回读校验写入结果 --------
    console.log("\n===== 3. read_text_file 读取刚写入的文件校验 =====");
    const verifyRes = await client.callTool({
      name: "read_text_file",
      arguments: {
        path: "test_write.txt"
      }
    });
    console.log("test_write.txt 内容：", JSON.stringify(verifyRes, null, 2));
    // -------- 读取 demo.txt 原有正向用例 --------
    console.log("\n===== 4. 读取静态测试文件 demo.txt =====");
    const demoRes = await client.callTool({
      name: "read_text_file",
      arguments: {
        path: "demo.txt"
      }
    });
    console.log("demo.txt 内容：", JSON.stringify(demoRes, null, 2));
    // -------- 异常用例：读取不存在的文件（链路不断开） --------
    console.log("\n===== 5. 异常用例：读取不存在文件 not_exist.txt =====");
    try {
      await client.callTool({
        name: "read_text_file",
        arguments: {
          path: "not_exist.txt"
        }
      });
    } catch (err) {
      console.log("✅捕获预期业务异常，MCP stdio连接保持存活：", err);
    }
    // -------- 新增负向用例：越界路径尝试（沙盒逃逸测试，重点！面试可以讲） --------
    console.log("\n===== 6. 安全负向：尝试沙盒逃逸 ../ 向上跳转 =====");
    try {
      await client.callTool({
        name: "read_text_file",
        arguments: {
          path: "../package.json"
        }
      });
    } catch (err) {
      console.log("✅沙盒拦截成功，禁止向上目录跳转：", err);
    }
    // ======================================================
  } catch (connErr) {
    console.error("❌ MCP服务连接失败", connErr);
  } finally {
    await client.close();
    console.log("\n🔌 MCP客户端已关闭");
  }
}

main().catch(console.error);
