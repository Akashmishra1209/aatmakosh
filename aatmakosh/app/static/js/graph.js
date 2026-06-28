/* AatmaKosh Knowledge Graph Visualizer (Pure JS HTML5 Canvas Force-Directed Layout) */

document.addEventListener("DOMContentLoaded", () => {
    initGraph();
});

function initGraph() {
    const canvas = document.getElementById("graph-canvas");
    if (!canvas) return;
    const showLabels = canvas.getAttribute("data-labels") || "hover";

    const ctx = canvas.getContext("2d");
    let width = canvas.clientWidth;
    let height = canvas.clientHeight;
    
    // Set internal resolution matching display
    canvas.width = width;
    canvas.height = height;

    // Handle resize
    window.addEventListener("resize", () => {
        width = canvas.clientWidth;
        height = canvas.clientHeight;
        canvas.width = width;
        canvas.height = height;
    });

    let nodes = [];
    let links = [];
    let selectedNode = null;
    let hoveredNode = null;
    
    // Pan and Zoom variables
    let offsetX = 0;
    let offsetY = 0;
    let scale = 1.0;
    let isPanning = false;
    let startPanX = 0;
    let startPanY = 0;

    // Simulation params
    const kRepulsion = 1200;
    const kAttraction = 0.05;
    const restLength = 100;
    const damping = 0.85;
    const gravity = 0.01;

    // Type Color Map matching themes.css variables
    const getColors = () => {
        const style = getComputedStyle(document.documentElement);
        return {
            belief: style.getPropertyValue('--color-belief').stripOr('#818cf8'),
            principle: style.getPropertyValue('--color-principle').stripOr('#22d3ee'),
            value: style.getPropertyValue('--color-value').stripOr('#34d399'),
            memory: style.getPropertyValue('--color-memory').stripOr('#fbbf24'),
            story: style.getPropertyValue('--color-story').stripOr('#e879f9'),
            intellectual: style.getPropertyValue('--color-intellectual').stripOr('#f87171'),
            textPrimary: style.getPropertyValue('--text-primary').stripOr('#f4f4f5'),
            textSecondary: style.getPropertyValue('--text-secondary').stripOr('#a1a1aa'),
            borderColor: style.getPropertyValue('--border-color').stripOr('#27272a'),
            bgPrimary: style.getPropertyValue('--bg-primary').stripOr('#09090b'),
        };
    };

    // Helper because JS doesn't have stripOr
    String.prototype.stripOr = function(fallback) {
        const val = this.trim();
        return val ? val : fallback;
    };

    // Load graph data
    fetch("/api/graph-data")
        .then(res => res.json())
        .then(data => {
            // Convert graph JSON data
            const nodeMap = {};
            
            nodes = data.nodes.map(n => {
                const node = {
                    id: n.id,
                    title: n.title,
                    slug: n.slug,
                    type: n.type,
                    confidence: n.confidence,
                    x: width / 2 + (Math.random() - 0.5) * 300,
                    y: height / 2 + (Math.random() - 0.5) * 300,
                    vx: 0,
                    vy: 0,
                    radius: 8 + (n.confidence * 6) // radius based on confidence
                };
                nodeMap[n.id] = node;
                return node;
            });

            links = data.links.map(l => {
                return {
                    source: nodeMap[l.source],
                    target: nodeMap[l.target],
                    type: l.type
                };
            }).filter(l => l.source && l.target); // keep valid connections

            // Start animation loop
            requestAnimationFrame(tick);
        });

    function tick() {
        updateSimulation();
        draw();
        requestAnimationFrame(tick);
    }

    function updateSimulation() {
        if (nodes.length === 0) return;

        // 1. Repulsion between all node pairs
        for (let i = 0; i < nodes.length; i++) {
            const nodeA = nodes[i];
            for (let j = i + 1; j < nodes.length; j++) {
                const nodeB = nodes[j];
                const dx = nodeB.x - nodeA.x;
                const dy = nodeB.y - nodeA.y;
                let dist = Math.sqrt(dx * dx + dy * dy);
                if (dist === 0) dist = 0.1;

                // Force magnitude
                const force = kRepulsion / (dist * dist);
                const fx = (dx / dist) * force;
                const fy = (dy / dist) * force;

                // Repel away
                if (nodeA !== selectedNode) {
                    nodeA.vx -= fx;
                    nodeA.vy -= fy;
                }
                if (nodeB !== selectedNode) {
                    nodeB.vx += fx;
                    nodeB.vy += fy;
                }
            }
        }

        // 2. Attraction along links
        links.forEach(link => {
            const nodeA = link.source;
            const nodeB = link.target;
            const dx = nodeB.x - nodeA.x;
            const dy = nodeB.y - nodeA.y;
            const dist = Math.sqrt(dx * dx + dy * dy) || 0.1;
            
            // Force proportional to offset from restLength
            const force = kAttraction * (dist - restLength);
            const fx = (dx / dist) * force;
            const fy = (dy / dist) * force;

            if (nodeA !== selectedNode) {
                nodeA.vx += fx;
                nodeA.vy += fy;
            }
            if (nodeB !== selectedNode) {
                nodeB.vx -= fx;
                nodeB.vy -= fy;
            }
        });

        // 3. Gravity/Centering and positions update
        const centerX = width / 2;
        const centerY = height / 2;

        nodes.forEach(node => {
            if (node === selectedNode) return;

            // Gravitate to center
            node.vx += (centerX - node.x) * gravity;
            node.vy += (centerY - node.y) * gravity;

            // Apply velocity and damp
            node.x += node.vx;
            node.y += node.vy;
            node.vx *= damping;
            node.vy *= damping;
        });
    }

    function draw() {
        ctx.clearRect(0, 0, width, height);
        ctx.save();
        
        // Apply camera Offset and Scale
        ctx.translate(offsetX + width/2, offsetY + height/2);
        ctx.scale(scale, scale);
        ctx.translate(-width/2, -height/2);

        const colors = getColors();

        // 1. Draw Links
        links.forEach(link => {
            ctx.beginPath();
            ctx.moveTo(link.source.x, link.source.y);
            ctx.lineTo(link.target.x, link.target.y);
            ctx.strokeStyle = colors.borderColor;
            ctx.lineWidth = 1;
            ctx.stroke();
            
            // Label on link if hovered
            if (hoveredNode === link.source || hoveredNode === link.target) {
                ctx.save();
                ctx.fillStyle = colors.textSecondary;
                ctx.font = "9px system-ui";
                const midX = (link.source.x + link.target.x) / 2;
                const midY = (link.source.y + link.target.y) / 2;
                ctx.fillText(link.type, midX + 5, midY - 5);
                ctx.restore();
            }
        });

        // 2. Draw Nodes
        nodes.forEach(node => {
            ctx.beginPath();
            ctx.arc(node.x, node.y, node.radius, 0, 2 * Math.PI);
            
            // Type color selection
            let color = colors.belief;
            const type = node.type.toLowerCase();
            if (type.includes('belief')) color = colors.belief;
            else if (type.includes('principle')) color = colors.principle;
            else if (type.includes('value')) color = colors.value;
            else if (type.includes('memory') || type.includes('event')) color = colors.memory;
            else if (type.includes('story') || type.includes('conversation')) color = colors.story;
            else if (type.includes('concept') || type.includes('skill') || type.includes('idea') || type.includes('lesson')) color = colors.intellectual;
            
            ctx.fillStyle = color;
            ctx.fill();

            // Outline selected node
            if (node === selectedNode) {
                ctx.strokeStyle = colors.textPrimary;
                ctx.lineWidth = 3;
                ctx.stroke();
            } else if (node === hoveredNode) {
                ctx.strokeStyle = colors.textPrimary;
                ctx.lineWidth = 1.5;
                ctx.stroke();
            }

            // Text titles for nodes
            ctx.fillStyle = colors.textPrimary;
            ctx.font = node === hoveredNode ? "bold 12px system-ui" : "10px system-ui";
            ctx.textAlign = "center";
            
            // Draw title text slightly offset below node
            if (showLabels === 'all' || node === hoveredNode || scale > 0.8) {
                ctx.fillText(node.title, node.x, node.y + node.radius + 14);
            }
        });

        ctx.restore();
    }

    // --- Interactive Mouse Handlers ---
    
    function getMouseCoords(e) {
        const rect = canvas.getBoundingClientRect();
        const clientX = e.clientX - rect.left;
        const clientY = e.clientY - rect.top;
        
        // Transform screen coords to world coords taking pan/zoom into account
        const worldX = (clientX - offsetX - width/2) / scale + width/2;
        const worldY = (clientY - offsetY - height/2) / scale + height/2;
        
        return { clientX, clientY, worldX, worldY };
    }

    canvas.addEventListener("mousedown", (e) => {
        const { clientX, clientY, worldX, worldY } = getMouseCoords(e);
        
        // Check node click
        let clickedNode = null;
        for (let i = nodes.length - 1; i >= 0; i--) {
            const node = nodes[i];
            const dx = node.x - worldX;
            const dy = node.y - worldY;
            const dist = Math.sqrt(dx * dx + dy * dy);
            if (dist < node.radius + 6) {
                clickedNode = node;
                break;
            }
        }

        if (clickedNode) {
            selectedNode = clickedNode;
            selectedNode.vx = 0;
            selectedNode.vy = 0;
        } else {
            // Start panning
            isPanning = true;
            startPanX = clientX - offsetX;
            startPanY = clientY - offsetY;
        }
    });

    canvas.addEventListener("mousemove", (e) => {
        const { clientX, clientY, worldX, worldY } = getMouseCoords(e);

        if (selectedNode) {
            // Drag node
            selectedNode.x = worldX;
            selectedNode.y = worldY;
            selectedNode.vx = 0;
            selectedNode.vy = 0;
        } else if (isPanning) {
            // Drag camera
            offsetX = clientX - startPanX;
            offsetY = clientY - startPanY;
        } else {
            // Check hover
            let hover = null;
            for (let i = nodes.length - 1; i >= 0; i--) {
                const node = nodes[i];
                const dx = node.x - worldX;
                const dy = node.y - worldY;
                const dist = Math.sqrt(dx * dx + dy * dy);
                if (dist < node.radius + 6) {
                    hover = node;
                    break;
                }
            }
            hoveredNode = hover;
            canvas.style.cursor = hover ? "pointer" : isPanning ? "grabbing" : "default";
        }
    });

    window.addEventListener("mouseup", (e) => {
        if (selectedNode) {
            // If mouse didn't drag, click redirects to view
            const { worldX, worldY } = getMouseCoords(e);
            const dx = selectedNode.x - worldX;
            const dy = selectedNode.y - worldY;
            const dist = Math.sqrt(dx * dx + dy * dy);
            
            // Redirect if small distance (meaning single click, not dragging)
            if (dist < 5) {
                window.location.href = `/entry/${selectedNode.slug}`;
            }
            selectedNode = null;
        }
        isPanning = false;
    });

    // Zoom handlers
    canvas.addEventListener("wheel", (e) => {
        e.preventDefault();
        const zoomIntensity = 0.05;
        if (e.deltaY < 0) {
            scale = Math.min(scale + zoomIntensity, 3.0);
        } else {
            scale = Math.max(scale - zoomIntensity, 0.2);
        }
    });

    // Graph UI zoom buttons
    const btnZoomIn = document.getElementById("btn-zoom-in");
    const btnZoomOut = document.getElementById("btn-zoom-out");
    const btnZoomReset = document.getElementById("btn-zoom-reset");

    if (btnZoomIn) btnZoomIn.addEventListener("click", () => scale = Math.min(scale + 0.2, 3.0));
    if (btnZoomOut) btnZoomOut.addEventListener("click", () => scale = Math.max(scale - 0.2, 0.2));
    if (btnZoomReset) {
        btnZoomReset.addEventListener("click", () => {
            scale = 1.0;
            offsetX = 0;
            offsetY = 0;
        });
    }
}
