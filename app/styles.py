APP_STYLE = """
QMainWindow, QWidget {
    background: #0f172a;
    color: #d8e0ee;
    font-family: 'Segoe UI';
    font-size: 13px;
}

#sidebar {
    background: #0f172a;
    border-right: 1px solid #263449;
}
#chatSidebar {
    background: #152032;
    border-right: 1px solid #263449;
}
#brand {
    color: #4566c4;
    font-size: 18px;
    font-weight: 700;
}
#tagline {
    color: #65758f;
    font-size: 9px;
    letter-spacing: 2px;
    padding-left: 30px;
}
#navButton {
    background: transparent;
    border: 0;
    border-radius: 10px;
    color: #8695ad;
    min-height: 40px;
    padding: 0 12px;
    text-align: left;
}
#navButton:hover {
    background: #18263b;
    color: #dce5f5;
}
#navButton:checked {
    background: #0b1442;
    border-left: 3px solid #4566c4;
    color: #e5ebff;
}
#navDivider {
    background: transparent;
    border: 0;
    border-top: 1px solid #28364b;
    max-height: 1px;
}
#smallStatus, #hint, #footnote {
    color: #687995;
    font-size: 11px;
}
#secondaryTitle {
    color: #eef2fa;
    font-size: 20px;
    font-weight: 600;
    padding: 2px 10px 8px;
}
#secondaryNewChat {
    background: transparent;
    border: 0;
    border-radius: 9px;
    color: #dce5f4;
    min-height: 36px;
    padding: 0 10px;
    text-align: left;
}
#secondaryNewChat:hover {
    background: #1c2b43;
}
#chatSearch, QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background: #1e293b;
    border: 1px solid #33445d;
    border-radius: 9px;
    color: #dce5f4;
    min-height: 32px;
    padding: 0 10px;
    selection-background-color: #4566c4;
}
#chatSearch {
    background: #1e293b;
    border-color: #35465f;
}
#chatSearch:focus, QLineEdit:focus, QComboBox:focus,
QSpinBox:focus, QDoubleSpinBox:focus {
    border: 1px solid #5878d8;
}
#chatList {
    background: transparent;
    border: 0;
    outline: 0;
    padding: 0 2px;
}
#chatList::item {
    border-radius: 8px;
    color: #c0cadb;
    min-height: 30px;
    padding: 4px 10px;
}
#chatList::item:hover {
    background: #1b293e;
}
#chatList::item:selected {
    background: #1b2e5b;
    color: #e7edff;
}
#chatList::item:disabled {
    background: transparent;
    color: #63748e;
    font-size: 10px;
    font-weight: 700;
}
#pageTitle {
    color: #f0f3fa;
    font-size: 21px;
    font-weight: 600;
}
#connection {
    color: #8190a8;
    font-size: 10px;
}
#welcome {
    color: #eff3fa;
    font-size: 27px;
    font-weight: 500;
}
#robotState {
    color: #8da6f5;
    font-size: 12px;
    letter-spacing: 1px;
}
#actionButton {
    background: #253967;
    border: 1px solid #3e5c9c;
    border-radius: 9px;
    color: #e1e9ff;
    padding: 10px 16px;
}
#actionButton:hover {
    background: #304a80;
}
#panel {
    background: #142033;
    border: 1px solid #293a53;
    border-radius: 14px;
    padding: 22px;
}
#assistantMessage, #userMessageRow {
    background: transparent;
    border: 0;
}
#assistantAvatar {
    background: #1b2d5b;
    border-radius: 14px;
    color: #9bb0ff;
    font-size: 16px;
    min-height: 28px;
    min-width: 28px;
    qproperty-alignment: AlignCenter;
}
#assistantName {
    color: #aebbd0;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1px;
}
#userMessagePill {
    background: #17294f;
    border: 1px solid #263c6b;
    border-radius: 16px;
}
#messageText {
    background: transparent;
    border: 0;
    color: #c9d2e2;
    padding: 0;
    selection-background-color: #4566c4;
}
#messageAction {
    background: transparent;
    border: 0;
    border-radius: 7px;
    color: #7f91ae;
    font-size: 11px;
    padding: 5px 7px;
}
#messageAction:hover {
    background: #1a2940;
    color: #d7e0f0;
}
#composer {
    background: #152032;
    border: 1px solid #26374f;
    border-radius: 16px;
}
#composerInput {
    background: transparent;
    border: 0;
    color: #e4eaf4;
    font-size: 14px;
    min-height: 35px;
    padding: 2px 4px;
}
#composerChip {
    background: #1e2a3f;
    border: 1px solid #34445d;
    border-radius: 12px;
    color: #ccd7eb;
    font-size: 11px;
    min-height: 27px;
    padding: 0 8px;
}
#sendButton {
    background: #3b5eaf;
    border: 0;
    border-radius: 14px;
    color: #f5f7ff;
    font-size: 19px;
    font-weight: 600;
    min-height: 40px;
    min-width: 42px;
}
#sendButton:hover {
    background: #496cc0;
}
QCheckBox {
    color: #c8d2e3;
    spacing: 8px;
}
QComboBox QAbstractItemView {
    background: #1b293e;
    border: 1px solid #33445d;
    color: #dce5f4;
    selection-background-color: #2c4378;
}
QPushButton {
    background: #202d41;
    border: 1px solid #33445d;
    border-radius: 8px;
    color: #cbd5e5;
    padding: 7px 10px;
}
QPushButton:hover {
    background: #293a53;
}
QScrollArea {
    background: transparent;
    border: 0;
}
QScrollBar:vertical {
    background: transparent;
    margin: 2px;
    width: 8px;
}
QScrollBar::handle:vertical {
    background: #354761;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover {
    background: #4b5f7c;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
"""
