import fetch from "node-fetch";

/**
 * Agent批量评测脚本
 * 功能：批量执行评测用例，关键词校验，输出汇总通过率
 * 使用说明：
 *  1. USE_MOCK = true  使用模拟返回，仓库演示模式，无需API密钥（当前默认）
 *  2. USE_MOCK = false 调用真实DeepSeek API，需安装dotenv、配置.env环境变量DEEPSEEK_API_KEY
 *  Windows(GitBash): export DEEPSEEK_API_KEY="你的key"
 */

// mock开关：true=演示模式；false=调用真实大模型接口
const USE_MOCK = true;

interface EvalCase {
  id: string;
  prompt: string;
  expectKeywords: string[];
}

// 评测用例集合
const evalCases: EvalCase[] = [
  {
    id: "case-001",
    prompt: "简单介绍什么是AI Agent",
    expectKeywords: ["工具调用", "规划"]
  },
  {
    id: "case-002",
    prompt: "1+2等于几",
    expectKeywords: ["3"]
  }
];

async function runSingleCase(c: EvalCase, apiKey: string, baseUrl: string, modelName: string) {
  let content: string = "";

  if (USE_MOCK) {
    // 模拟模型返回，不发起网络请求
    if (c.id === "case-001") {
      content = "AI Agent包含工具调用、规划思考能力。";
    } else if (c.id === "case-002") {
      content = "3";
    }
  } else {
    // 真实调用LLM API（暂不使用）
    const resp = await fetch(`${baseUrl}/chat/completions`, {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${apiKey}`,
        "Content-Type": "application/json"
      },
      body: JSON.stringify({
        model: modelName,
        messages: [{ role: "user", content: c.prompt }],
        temperature: 0.1
      })
    });

    console.log(`[${c.id}] http status:`, resp.status);
    const data = await resp.json() as any;
    console.log(`[${c.id}] response:`, JSON.stringify(data, null, 2));
    content = data?.choices?.[0]?.message?.content ?? "";
  }

  console.log(`【case ${c.id}模型输出】`, content);

  const hitCount = c.expectKeywords.filter(k => content.includes(k)).length;
  const pass = hitCount === c.expectKeywords.length;

  return {
    caseId: c.id,
    pass,
    hitCount,
    totalExpect: c.expectKeywords.length,
    output: content
  };
}

async function main() {
  const apiKey = process.env.DEEPSEEK_API_KEY || "";
  console.log("apiKey长度：", apiKey.length);

  if (!USE_MOCK && apiKey.length === 0) {
    console.error("错误：未设置环境变量 DEEPSEEK_API_KEY");
    return;
  }

  const baseUrl = "https://api.deepseek.com/v1";
  const modelName = "deepseek-chat";

  console.log(`开始批量评测，用例总数：${evalCases.length}`);
  const resultList = [];

  for (const item of evalCases) {
    const res = await runSingleCase(item, apiKey, baseUrl, modelName);
    console.log(`case ${res.caseId} ${res.pass ? "✅ PASS" : "❌FAIL"}`);
    resultList.push(res);
  }

  const passTotal = resultList.filter(r => r.pass).length;
  console.log("\n===== 汇总结果 =====");
  console.log(`总用例：${resultList.length}，通过：${passTotal}`);
  console.log(`通过率：${(passTotal / resultList.length * 100).toFixed(1)}%`);
}

main().catch(console.error);
