from __future__ import annotations


ABI_REGISTRY = {
    "erc20": [
        {
            "constant": False,
            "inputs": [
                {"name": "spender", "type": "address"},
                {"name": "amount", "type": "uint256"},
            ],
            "name": "approve",
            "outputs": [{"name": "", "type": "bool"}],
            "type": "function",
        },
        {
            "constant": False,
            "inputs": [
                {"name": "to", "type": "address"},
                {"name": "amount", "type": "uint256"},
            ],
            "name": "transfer",
            "outputs": [{"name": "", "type": "bool"}],
            "type": "function",
        }
    ],
    "uniswap_v2_router": [
        {
            "inputs": [],
            "name": "WUSDC",
            "outputs": [{"name": "", "type": "address"}],
            "stateMutability": "view",
            "type": "function",
        },
        {
            "inputs": [
                {"name": "amountIn", "type": "uint256"},
                {"name": "amountOutMin", "type": "uint256"},
                {"name": "path", "type": "address[]"},
                {"name": "to", "type": "address"},
                {"name": "deadline", "type": "uint256"},
            ],
            "name": "swapExactTokensForTokens",
            "outputs": [{"name": "amounts", "type": "uint256[]"}],
            "stateMutability": "nonpayable",
            "type": "function",
        },
        {
            "inputs": [
                {"name": "amountOutMin", "type": "uint256"},
                {"name": "path", "type": "address[]"},
                {"name": "to", "type": "address"},
                {"name": "deadline", "type": "uint256"},
            ],
            "name": "swapExactUSDCForTokens",
            "outputs": [{"name": "amounts", "type": "uint256[]"}],
            "stateMutability": "payable",
            "type": "function",
        },
        {
            "inputs": [
                {"name": "tokenA", "type": "address"},
                {"name": "tokenB", "type": "address"},
                {"name": "amountADesired", "type": "uint256"},
                {"name": "amountBDesired", "type": "uint256"},
                {"name": "amountAMin", "type": "uint256"},
                {"name": "amountBMin", "type": "uint256"},
                {"name": "to", "type": "address"},
                {"name": "deadline", "type": "uint256"},
            ],
            "name": "addLiquidity",
            "outputs": [
                {"name": "amountA", "type": "uint256"},
                {"name": "amountB", "type": "uint256"},
                {"name": "liquidity", "type": "uint256"},
            ],
            "stateMutability": "nonpayable",
            "type": "function",
        },
        {
            "inputs": [
                {"name": "token", "type": "address"},
                {"name": "amountTokenDesired", "type": "uint256"},
                {"name": "amountTokenMin", "type": "uint256"},
                {"name": "amountUSDCMin", "type": "uint256"},
                {"name": "to", "type": "address"},
                {"name": "deadline", "type": "uint256"},
            ],
            "name": "addLiquidityUSDC",
            "outputs": [
                {"name": "amountToken", "type": "uint256"},
                {"name": "amountUSDC", "type": "uint256"},
                {"name": "liquidity", "type": "uint256"},
            ],
            "stateMutability": "payable",
            "type": "function",
        },
    ],
    "gateway_wallet": [
        {
            "inputs": [
                {"name": "token", "type": "address"},
                {"name": "value", "type": "uint256"},
            ],
            "name": "deposit",
            "outputs": [],
            "stateMutability": "nonpayable",
            "type": "function",
        }
    ],
    "unitflow_nft": [
        {
            "inputs": [],
            "name": "mintGenesis",
            "outputs": [],
            "stateMutability": "nonpayable",
            "type": "function",
        },
        {
            "inputs": [{"name": "tweetUrl", "type": "string"}],
            "name": "mintActivity",
            "outputs": [],
            "stateMutability": "nonpayable",
            "type": "function",
        },
    ],
    "generic_router": [
        {
            "inputs": [
                {"name": "recipient", "type": "address"},
                {"name": "amount", "type": "uint256"},
            ],
            "name": "bridge",
            "outputs": [],
            "stateMutability": "nonpayable",
            "type": "function",
        },
        {
            "inputs": [
                {"name": "amountIn", "type": "uint256"},
                {"name": "fromSymbol", "type": "string"},
                {"name": "toSymbol", "type": "string"},
            ],
            "name": "swap",
            "outputs": [],
            "stateMutability": "nonpayable",
            "type": "function",
        },
        {
            "inputs": [
                {"name": "tokenA", "type": "string"},
                {"name": "tokenB", "type": "string"},
                {"name": "amountA", "type": "uint256"},
                {"name": "amountB", "type": "uint256"},
            ],
            "name": "addLiquidity",
            "outputs": [],
            "stateMutability": "nonpayable",
            "type": "function",
        },
        {
            "inputs": [{"name": "owner", "type": "address"}],
            "name": "deployCounter",
            "outputs": [],
            "stateMutability": "nonpayable",
            "type": "function",
        },
        {
            "inputs": [{"name": "owner", "type": "address"}],
            "name": "interactCounter",
            "outputs": [],
            "stateMutability": "nonpayable",
            "type": "function",
        },
    ],
}



def get_abi(action_spec: dict):
    if "abi" in action_spec and action_spec["abi"] is not None:
        return action_spec["abi"]
    ref = action_spec.get("abi_ref")
    if ref not in ABI_REGISTRY:
        raise ValueError(f"Unknown abi_ref '{ref}'")
    return ABI_REGISTRY[ref]
